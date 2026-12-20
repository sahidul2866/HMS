"""Built Angular -> real API -> disposable PostgreSQL schema acceptance."""
import json
import os
import socket
import subprocess
import threading
import time
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import Depends
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from test_opd_workflow_integration import database, seed
from test_hospital_licensing import signing_keys, signed_token


@pytest.mark.skipif(os.environ.get('HMS_RUN_BROWSER_TESTS')!='1', reason='Build frontend and enable browser checks')
@pytest.mark.parametrize('modules', [['M08','M10','M16','M18'], ['M10'], ['M08'], ['M16'], ['M18'], ['M16','M18'], ['M19']])
def test_saveon_licensed_pages_and_report_reconciliation(database, signing_keys, monkeypatch, tmp_path, modules):
    import uvicorn
    from app.main import app
    from app.core.config import get_settings
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    from app.models.base import Base
    from app.models.user import User
    from app.models.billing import BillingItemConfig
    from app.modules.billing.service import BillingServiceManager
    from app.modules.licensing.service import LicenseService
    from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate, BillingPaymentCreate
    settings=get_settings()
    monkeypatch.setattr(settings,'license_enforcement',True)
    monkeypatch.setattr(settings,'hospital_id',str(uuid4()))
    monkeypatch.setattr(settings,'license_public_key',signing_keys[1])
    schema='saveon_browser_'+uuid4().hex
    with database.engine.begin() as connection:connection.execute(text(f'CREATE SCHEMA {schema}'))
    engine=database.engine.execution_options(schema_translate_map={None:schema})
    Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as session:
        actor,doctors,patient,slot=seed(session)
        actor_id=actor.id
        LicenseService(session).activate(signed_token(signing_keys,settings,modules=['M08','M10','M16','M18']),actor,{})
        config=BillingItemConfig(branch_id=actor.branch_id,source_module='custom',source_entity_id=uuid4(),service_code='BROWSER-CONSULT',service_name='Browser consultation',unit_price=1000)
        session.add(config);session.flush()
        manager=BillingServiceManager(session)
        invoice=manager.create_invoice(BillingInvoiceCreate(patient_id=patient.id,items=[BillingInvoiceItemCreate(billing_service_id=config.id,quantity=1)]),actor,{})
        manager.create_payment(invoice.id,BillingPaymentCreate(amount=400,payment_method='cash'),actor,{})
        manager.create_payment(invoice.id,BillingPaymentCreate(amount=200,payment_method='cheque',reference_number='BROWSER-CHQ',bank_name='Browser test bank',cheque_date='2026-12-12',status='pending'),actor,{})
        session.commit()
        patient_id=patient.id
        import jwt
        issued = jwt.decode(LicenseService(session).current().token, options={"verify_signature": False})["iat"]
        LicenseService(session).activate(signed_token(signing_keys,settings,modules=modules,iat=issued,revision=2),actor,{})
    def test_db():
        with Session(engine,expire_on_commit=False) as session:yield session
    def test_user(db=Depends(get_db)):
        return db.get(User,actor_id)
    original=app.dependency_overrides.copy()
    app.dependency_overrides[get_db]=test_db
    app.dependency_overrides[get_current_user]=test_user
    sock=socket.socket();sock.bind(('127.0.0.1',0));api_port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,log_level='error',lifespan='off'))
    thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
    root=Path(__file__).resolve().parents[2]
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    static=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root/'frontend/dist/mediprofit-frontend/browser')))
    static_thread=threading.Thread(target=static.serve_forever,daemon=True);static_thread.start()
    try:
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        result=subprocess.run(['node',str(root/'frontend/e2e/saveon-features.cjs')],cwd=root,env={**os.environ,'HMS_TEST_UI':f'http://127.0.0.1:{static.server_port}','HMS_TEST_API':f'http://127.0.0.1:{api_port}','HMS_TEST_PATIENT':str(patient_id),'HMS_TEST_MODULES':','.join(modules)},capture_output=True,text=True,timeout=240)
        assert result.returncode==0,result.stdout+'\n'+result.stderr
        print(result.stdout)
    finally:
        server.should_exit=True;thread.join(10);static.shutdown();static.server_close()
        app.dependency_overrides.clear();app.dependency_overrides.update(original)
        with database.engine.begin() as connection:connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))
