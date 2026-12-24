"""Exercise the production API entrypoint and real browser against disposable Docker data.

Run with backend/.venv/bin/python deployment/digitalocean/verify_readiness.py.
The official-logo/domain/commercial-license release inputs are reported separately.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
from uuid import uuid4

from alembic.config import Config
from alembic.script import ScriptDirectory
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import jwt

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'.runtime/saveon-readiness'
PROJECT = 'saveon-readiness'


def command(args, log, *, env=None):
    with (OUTPUT/log).open('a') as target:
        result = subprocess.run(args,cwd=ROOT,env=env,stdout=target,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed; see {OUTPUT/log}')


def sql(query):
    return subprocess.check_output(['docker','exec',PROJECT+'-db-1','psql','-U','saveon','-d','saveon','-tAc',query],text=True).strip()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep',action='store_true',help='Keep only this disposable test stack for inspection')
    args=parser.parse_args()
    OUTPUT.mkdir(parents=True,exist_ok=True);OUTPUT.chmod(0o700)
    existing=subprocess.check_output(['docker','ps','-aq','--filter','label=com.docker.compose.project='+PROJECT],text=True).strip()
    if existing: raise RuntimeError('A saveon-readiness project already exists. Inspect/remove that disposable project before rerunning; it will not be overwritten.')
    for log in ['frontend-build.log','containers.log','browser.log','restart.log','cleanup.log']:
        (OUTPUT/log).write_text('')
    profile=json.loads((ROOT/'deployment/hospitals/saveon.json').read_text())
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    private=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    now=int(time.time())
    token=jwt.encode(dict(iss='mediprofit-licensing',aud='mediprofit-hospital',version=1,jti=str(uuid4()),hospital_id=profile['hospital_id'],hospital_name=profile['branding']['name'],modules=profile['purchased_modules'],iat=now-10,nbf=now-10,exp=now+86400,revision=1,status='active'),private,algorithm='RS256')
    credentials=dict(username='readiness_admin',password=secrets.token_urlsafe(24),new_password=secrets.token_urlsafe(24))
    database_password=secrets.token_urlsafe(24)
    environment=dict(POSTGRES_PASSWORD=database_password,DATABASE_URL=f'postgresql+psycopg://saveon:{database_password}@db:5432/saveon',SECRET_KEY=secrets.token_urlsafe(48),HOSPITAL_ID=profile['hospital_id'],LICENSE_PUBLIC_KEY=public,HMS_LICENSE_TOKEN=token,HMS_ADMIN_USERNAME=credentials['username'],HMS_ADMIN_EMAIL='readiness@example.test',HMS_ADMIN_PASSWORD=credentials['password'],FRONTEND_ORIGINS='http://127.0.0.1:18100',SAVEON_DOMAIN='readiness.invalid',ACME_EMAIL='readiness@example.test',GEMINI_API_KEY='',AZURE_SPEECH_KEY='')
    environment.update(RELEASE_SHA='readiness',SAVEON_ADDRESS='127.0.0.1',HMS_DB_OWNER_PASSWORD=secrets.token_urlsafe(24),HMS_DB_APP_PASSWORD=secrets.token_urlsafe(24))
    environment['DATABASE_URL']='postgresql+psycopg://saveon_app:'+environment['HMS_DB_APP_PASSWORD']+'@db:5432/saveon'
    environment['HMS_MIGRATION_DATABASE_URL']='postgresql+psycopg://saveon_owner:'+environment['HMS_DB_OWNER_PASSWORD']+'@db:5432/saveon'
    api_environment={k:v for k,v in environment.items() if k not in ['POSTGRES_PASSWORD','HMS_DB_OWNER_PASSWORD','HMS_DB_APP_PASSWORD']}
    (OUTPUT/'api.env').write_text('\n'.join(k+'='+json.dumps(v) for k,v in api_environment.items())+'\n');(OUTPUT/'api.env').chmod(0o600)
    for name,content in [('stack.env','\n'.join(k+'='+json.dumps(v) for k,v in environment.items())+'\n'),('credentials.json',json.dumps(credentials))]:
        (OUTPUT/name).write_text(content);(OUTPUT/name).chmod(0o600)
    (OUTPUT/'override.yml').write_text(f'services:\n  db:\n    build:\n      context: {ROOT}\n      dockerfile: deployment/digitalocean/postgres.Dockerfile\n  api:\n    build:\n      context: {ROOT}\n      dockerfile: backend/Dockerfile\n    env_file: !override\n      - {OUTPUT}/api.env\n    ports:\n      - "127.0.0.1:18080:8000"\n')
    compose=['docker','compose','-p',PROJECT,'--env-file',str(OUTPUT/'stack.env'),'-f',str(ROOT/'deployment/digitalocean/compose.production.yml'),'-f',str(OUTPUT/'override.yml')]
    summary={'started_at':datetime.now(timezone.utc).isoformat(),'checks':[],'release_blockers':[], 'unverified_release_checks':['Production frontend image with the official logo','DNS/HTTPS on the target DigitalOcean Droplet','Confirmed doctor roster, local-time schedules and service prices']}
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():
        summary['release_blockers'].append('Release implementation/deployment files have uncommitted or untracked changes')
    if not (ROOT/'frontend/src/assets/hospital/saveon-logo.jpg').is_file():summary['release_blockers'].append('Official logo file is missing; production web image build remains blocked')
    if not (ROOT/'deployment/digitalocean/.env').is_file():summary['release_blockers'].append('Confirmed production domain, secrets and commercial license environment are not configured')
    try:
        command(['npm','--prefix','frontend','run','build'],'frontend-build.log',env={**os.environ,'HMS_LIS_INTEGRATION_ENABLED':'false','HMS_HOSPITAL_PROFILE':'../deployment/hospitals/saveon.json','MEDIPROFIT_API_BASE_URL':'http://localhost:8000/api/v1'})
        summary['checks'].append('Frontend production bundle')
        command(compose+['up','-d','--build','--wait','--wait-timeout','180','db','api'],'containers.log')
        baseline=sql("SELECT json_build_object('migration',(SELECT version_num FROM alembic_version),'users',(SELECT count(*) FROM users),'departments',(SELECT count(*) FROM departments),'patients',(SELECT count(*) FROM patients),'invoices',(SELECT count(*) FROM billing_invoices))")
        baseline=json.loads(baseline)
        migration_config=Config(str(ROOT/'backend/alembic.ini'))
        migration_config.set_main_option('script_location',str(ROOT/'backend/alembic'))
        heads=ScriptDirectory.from_config(migration_config).get_heads()
        assert len(heads)==1, 'Merge Alembic heads before releasing'
        directory=json.loads((ROOT/'deployment/hospitals/saveon-directory.json').read_text())
        expected_doctors=len(directory['doctors']) if profile.get('directory_import') == 'saveon-2026-12' else len(profile.get('doctors',[]))
        assert baseline=={'migration':heads[0],'users':1+expected_doctors,'departments':len(profile['departments']),'patients':0,'invoices':0}, baseline
        summary['baseline']=baseline;summary['checks'].append('Empty PostgreSQL database migrated and production seed completed')
        role_check = "from app.core.database import engine; from sqlalchemy import text; from sqlalchemy.exc import DBAPIError; import pathlib; c=engine.connect(); assert c.scalar(text('select current_user'))=='saveon_app'; assert not c.scalar(text(\"select has_schema_privilege(current_user,'public','CREATE')\")); assert b'HMS_MIGRATION_DATABASE_URL=' not in pathlib.Path('/proc/1/environ').read_bytes(); print('Least-privilege application role and migration credential removal verified')"
        command(['docker','exec',PROJECT+'-api-1','python','-c',role_check],'containers.log')
        summary['checks'].append('Runtime database role cannot create schema objects; migration credentials absent from API process')
        command(['node','frontend/e2e/saveon-deployment-readiness.cjs'],'browser.log')
        summary['checks'].append('Real authenticated browser and clinical/financial workflows')
        # Fingerprints never leave memory; restart must preserve the user's changed password and data.
        snapshot_query="SELECT json_build_object('password',(SELECT hashed_password FROM users WHERE username='readiness_admin'),'patients',(SELECT count(*) FROM patients),'invoices',(SELECT count(*) FROM billing_invoices),'deliveries',(SELECT count(*) FROM report_deliveries))"
        before=sql(snapshot_query)
        command(['docker','restart',PROJECT+'-api-1'],'restart.log')
        command(compose+['up','-d','--wait','--wait-timeout','180','db','api'],'restart.log')
        assert before==sql(snapshot_query),'Restart changed credentials or operational data'
        summary['checks'].append('Restart preserved changed password, patients, invoices and report deliveries')
        summary['technical_checks_passed']=True
    except Exception as error:
        summary['technical_checks_passed']=False;summary['failure']=str(error)
        raise
    finally:
        summary['release_ready']=False if summary['release_blockers'] or not summary.get('technical_checks_passed') else None
        (OUTPUT/'deployment-check.json').write_text(json.dumps(summary,indent=2))
        if not args.keep:
            try:
                command(compose+['down','-v','--remove-orphans'],'cleanup.log')
            finally:
                (OUTPUT/'stack.env').unlink(missing_ok=True);(OUTPUT/'credentials.json').unlink(missing_ok=True);(OUTPUT/'api.env').unlink(missing_ok=True)
        print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
