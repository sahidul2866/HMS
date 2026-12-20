"""Separate vendor control plane. Never mount its data/key directory in a hospital."""
import json
import os
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse
from uuid import UUID, uuid4

import httpx
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse
import jwt
from jwt import PyJWTError as JOSEError
from passlib.context import CryptContext
from pydantic import BaseModel, Field, field_validator

from app.core.licensing import SELLABLE_MODULES, included_modules
from app.core.module_registry import MODULE_CATALOG
from app.modules.licensing.service import LicenseClaims

DATA_DIR = Path(os.environ.get('VENDOR_DATA_DIR', str(Path(__file__).resolve().parents[2]/'.runtime/vendor')))
pwd = CryptContext(schemes=['pbkdf2_sha256'])
app = FastAPI(title='MediProfit Vendor Control', docs_url=None, redoc_url=None)


def config():
    try:
        return json.loads((DATA_DIR/'config.json').read_text())
    except FileNotFoundError:
        raise HTTPException(503, 'Vendor console has not been provisioned')


def database():
    db = sqlite3.connect(DATA_DIR/'vendor.sqlite3')
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS hospitals (id TEXT PRIMARY KEY, name TEXT NOT NULL, api_url TEXT, modules TEXT NOT NULL DEFAULT \'[]\', expires_at TEXT, status TEXT NOT NULL DEFAULT \'active\', revision INTEGER NOT NULL DEFAULT 0, token TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, actor TEXT NOT NULL, hospital_id TEXT NOT NULL, revision INTEGER NOT NULL, modules TEXT NOT NULL, status TEXT NOT NULL, published INTEGER NOT NULL)')
    return db


def authenticated(vendor_session: str | None = Cookie(default=None)):
    if not vendor_session: raise HTTPException(401, 'Sign in to Vendor Control')
    try:
        return jwt.decode(vendor_session, config()['session_secret'], algorithms=['HS256'], audience='vendor-control')
    except JOSEError:
        raise HTTPException(401, 'Vendor session has expired')


def authorized_write(actor=Depends(authenticated), x_csrf_token: str = Header(default='')):
    if not secrets.compare_digest(x_csrf_token, actor.get('csrf', '')):
        raise HTTPException(403, 'Invalid request token')
    return actor


@app.middleware('http')
async def private_responses(request: Request, call_next):
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


class Login(BaseModel):
    username: str = Field(max_length=150)
    password: str = Field(max_length=200)


@app.post('/api/login')
def login(payload: Login, response: Response):
    settings = config()
    if payload.username != settings['username'] or not pwd.verify(payload.password, settings['password_hash']):
        raise HTTPException(401, 'Invalid vendor username or password')
    csrf = secrets.token_urlsafe(32)
    session = jwt.encode({'sub': settings['username'], 'role': 'VENDOR_SUPER_ADMIN', 'csrf': csrf,
                          'aud': 'vendor-control', 'exp': datetime.now(UTC)+timedelta(hours=8)}, settings['session_secret'], algorithm='HS256')
    response.set_cookie('vendor_session', session, httponly=True, samesite='strict', secure=os.environ.get('VENDOR_SECURE_COOKIE','false').lower()=='true', max_age=8*3600)
    return {'username': settings['username'], 'role': 'VENDOR_SUPER_ADMIN', 'csrf': csrf}


@app.post('/api/logout')
def logout(response: Response, actor=Depends(authorized_write)):
    response.delete_cookie('vendor_session')
    return {'success': True}


@app.get('/api/session')
def session(actor=Depends(authenticated)):
    return {'username': actor['sub'], 'role': actor['role'], 'csrf': actor['csrf']}


@app.get('/api/catalog')
def catalog(actor=Depends(authenticated)):
    return [{'code': m.code, 'name': m.name, 'available': m.code in SELLABLE_MODULES,
             'includes': sorted(included_modules([m.code]))} for m in MODULE_CATALOG]


@app.get('/api/hospitals')
def hospitals(actor=Depends(authenticated)):
    with database() as db:
        rows = db.execute('SELECT id,name,api_url,modules,expires_at,status,revision FROM hospitals ORDER BY name').fetchall()
    return [{**dict(row), 'modules': json.loads(row['modules'])} for row in rows]


class Hospital(BaseModel):
    id: UUID
    name: str = Field(min_length=1, max_length=150)
    api_url: str | None = Field(default=None, max_length=300)

    @field_validator('api_url')
    @classmethod
    def valid_url(cls, value):
        if not value: return None
        parsed = urlparse(value)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('Use a plain hospital API base URL')
        if parsed.scheme != 'https' and not (parsed.scheme=='http' and parsed.hostname in {'localhost','127.0.0.1'}):
            raise ValueError('Use HTTPS, or HTTP only for a local preview')
        if not parsed.hostname: raise ValueError('Hospital API hostname is required')
        return value.rstrip('/')


@app.post('/api/hospitals')
def register(payload: Hospital, actor=Depends(authorized_write)):
    with database() as db:
        db.execute('INSERT INTO hospitals(id,name,api_url) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,api_url=excluded.api_url',
                   (str(payload.id),payload.name,payload.api_url))
    return {'id': str(payload.id)}


class Grant(BaseModel):
    modules: list[str] = Field(max_length=49)
    expires_at: datetime
    status: Literal['active','suspended'] = 'active'
    publish: bool = False


@app.post('/api/hospitals/{hospital_id}/license')
def issue(hospital_id: UUID, payload: Grant, actor=Depends(authorized_write)):
    now = int(datetime.now(UTC).timestamp())
    if payload.expires_at.tzinfo is None or int(payload.expires_at.timestamp()) <= now:
        raise HTTPException(422, 'Choose a future expiry with a timezone')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM hospitals WHERE id=?',(str(hospital_id),)).fetchone()
        if not row: raise HTTPException(404, 'Register this hospital first')
        try:
            claims = LicenseClaims(jti=uuid4(), hospital_id=hospital_id, hospital_name=row['name'], modules=payload.modules,
                                   iat=now, nbf=now, exp=int(payload.expires_at.timestamp()), revision=row['revision']+1, status=payload.status)
        except ValueError:
            raise HTTPException(422, 'Choose implemented modules; an active subscription needs at least one module')
        private = (DATA_DIR/'signing-private.pem').read_text()
        token = jwt.encode(claims.model_dump(mode='json'), private, algorithm='RS256')
        db.execute('UPDATE hospitals SET modules=?,expires_at=?,status=?,revision=?,token=? WHERE id=?',
                   (json.dumps(claims.modules),payload.expires_at.isoformat(),claims.status,claims.revision,token,str(hospital_id)))
        db.execute('INSERT INTO events(at,actor,hospital_id,revision,modules,status,published) VALUES(?,?,?,?,?,?,0)',
                   (datetime.now(UTC).isoformat(),actor['sub'],str(hospital_id),claims.revision,json.dumps(claims.modules),claims.status))
    published = False
    if payload.publish:
        if not row['api_url']: raise HTTPException(422, 'License saved. Add the hospital API URL before publishing')
        try:
            response = httpx.post(row['api_url']+'/licensing/vendor/activate',json={'token':token},timeout=20)
            response.raise_for_status()
            published = True
            with database() as db:
                db.execute('UPDATE events SET published=1 WHERE hospital_id=? AND revision=?',(str(hospital_id),claims.revision))
        except httpx.HTTPError:
            return {'published': False, 'token': token, 'revision': claims.revision, 'message':'License saved, but hospital activation failed. Check its public verification key and API URL, or import the signed license manually.'}
    return {'published': published, 'token': token, 'revision': claims.revision, 'modules': claims.modules,
            'included_modules': sorted(included_modules(claims.modules)) if claims.status=='active' else []}


@app.get('/api/hospitals/{hospital_id}/license')
def download(hospital_id: UUID, actor=Depends(authenticated)):
    with database() as db:
        row = db.execute('SELECT token FROM hospitals WHERE id=?',(str(hospital_id),)).fetchone()
    if not row or not row['token']: raise HTTPException(404, 'No license has been issued')
    return Response(row['token'],media_type='text/plain',headers={'Content-Disposition':f'attachment; filename="{hospital_id}.license"'})


@app.get('/')
def index():
    return FileResponse(Path(__file__).with_name('vendor_console.html'))
