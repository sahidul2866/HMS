from decimal import Decimal
from uuid import uuid4
import pytest
from sqlalchemy import select,func
from test_opd_workflow_integration import database,db,seed
from app.models.billing import BillingItemConfig,BillingPayment,BillingInvoice
from app.modules.billing.service import BillingServiceManager
from app.modules.billing.split_payments import batch,resolve
from app.schemas.billing import BillingInvoiceCreate,BillingInvoiceItemCreate,BillingPaymentCreate,BillingPaymentBatch,BillingPaymentStatusUpdate
from app.core.exceptions import AppException

def invoice_fixture(db):
    actor,_,patient,_=seed(db)
    config=BillingItemConfig(branch_id=actor.branch_id,source_module='custom',source_entity_id=uuid4(),service_code='SPLIT-TEST',service_name='Split test',unit_price=400)
    db.add(config);db.flush()
    manager=BillingServiceManager(db)
    payload=BillingInvoiceCreate(request_id=uuid4(),patient_id=patient.id,items=[BillingInvoiceItemCreate(billing_service_id=config.id,quantity=1)])
    invoice=manager.create_invoice(payload,actor,{})
    return actor,manager,invoice,payload

@pytest.mark.parametrize('entries',[
    [('cash',200),('card',200)], [('cash',100),('mobile_banking',100),('bangla_qr',200)]])
def test_split_full_and_idempotent_retry(db,entries):
    actor,manager,invoice,body=invoice_fixture(db)
    assert manager.create_invoice(body,actor,{}).id==invoice.id
    payments=[BillingPaymentCreate(amount=amount,payment_method=method,status="settled",reference_number='TEST-'+uuid4().hex[:12],payment_provider='bkash' if method=='mobile_banking' else None) for method,amount in entries]
    request=BillingPaymentBatch(request_id=uuid4(),payments=payments)
    result=batch(manager,invoice.id,request,actor,{})
    assert result.paid_amount==400 and result.due_amount==0 and result.payment_status=='paid'
    assert batch(manager,invoice.id,request,actor,{}).paid_amount==400
    assert db.scalar(select(func.count()).select_from(BillingPayment).where(BillingPayment.invoice_id==invoice.id))==len(entries)
    request.payments[0].amount=50
    with pytest.raises(AppException,match='different details'):batch(manager,invoice.id,request,actor,{})

def test_partial_due_and_pending_cheque(db):
    actor,manager,invoice,_=invoice_fixture(db)
    batch(manager,invoice.id,BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=100,payment_method='cash'),BillingPaymentCreate(amount=150,payment_method='mobile_banking',payment_provider='bkash',reference_number='TRX123456')]),actor,{})
    assert invoice.paid_amount==250 and invoice.due_amount==150
    result=batch(manager,invoice.id,BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=150,payment_method='cheque',reference_number='CHQ1234',bank_name='Test bank',cheque_date='2026-11-28',status='pending')]),actor,{})
    assert result.paid_amount==250 and result.due_amount==150
    payment=db.scalar(select(BillingPayment).where(BillingPayment.invoice_id==invoice.id,BillingPayment.status=='pending'))
    resolve(manager,invoice.id,payment.id,BillingPaymentStatusUpdate(status='settled',reason='Cleared at bank'),actor,{})
    assert invoice.paid_amount==400 and invoice.payment_status=='paid'
    resolve(manager,invoice.id,payment.id,BillingPaymentStatusUpdate(status='settled',reason='Retry after response lost'),actor,{})
    assert invoice.paid_amount==400

def test_pending_electronic_failure_then_due_collection(db):
    actor,manager,invoice,_=invoice_fixture(db)
    batch(manager,invoice.id,BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=400,payment_method='bangla_qr',reference_number='QR12345',status='pending')]),actor,{})
    assert invoice.paid_amount==0 and invoice.payment_status=='unpaid'
    p=db.scalar(select(BillingPayment).where(BillingPayment.invoice_id==invoice.id))
    resolve(manager,invoice.id,p.id,BillingPaymentStatusUpdate(status='failed',reason='Transfer failed'),actor,{})
    result=batch(manager,invoice.id,BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=400,payment_method='cash',cash_received=500)]),actor,{})
    assert result.paid_amount==400 and result.due_amount==0

def test_batch_failure_is_atomic(db):
    actor,manager,invoice,_=invoice_fixture(db)
    with pytest.raises(AppException):
        with db.begin_nested():
            batch(manager,invoice.id,BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=200,payment_method='cash'),BillingPaymentCreate(amount=300,payment_method='card',reference_number='CARD123')]),actor,{},commit=False)
    db.refresh(invoice)
    assert invoice.paid_amount==0
    assert db.scalar(select(func.count()).select_from(BillingPayment).where(BillingPayment.invoice_id==invoice.id))==0

def test_decimal_validation_and_reference_uniqueness(db):
    from pydantic import ValidationError
    for amount in ['-1','0','1.001','NaN']:
        with pytest.raises(ValidationError):BillingPaymentCreate(amount=amount,payment_method='cash')
    actor,manager,invoice,_=invoice_fixture(db)
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='card',reference_number='CARD123'),actor,{})
    with pytest.raises(AppException,match='already recorded'):manager.create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='card',reference_number='CARD123'),actor,{})

def test_pending_excluded_from_reports_cash_and_serial(db):
    from test_appointment_journey import setup
    from app.modules.reporting.repository import ReportingRepository
    from app.modules.billing.operations import BillingOperations
    actor,patient,a,journey,manager,invoice,_=setup(db)
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=200,payment_method='cash'),actor,{})
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=300,payment_method='bangla_qr',reference_number='PENDING-REPORT'),actor,{})
    report=ReportingRepository(db)
    assert report._sum(BillingPayment.amount,BillingPayment,branch_id=actor.branch_id)==200
    assert BillingOperations(db).cash_balance(actor)['expected_amount']==200
    from app.modules.patients.service import PatientsService
    history=PatientsService(db).get_clinical_history(patient.id,actor)
    assert len(history.billing_payments)==1 and Decimal(history.billing_payments[0].amount)==200
    assert not journey.confirmation(a.id,actor)['serial_confirmed']
    pending=db.scalar(select(BillingPayment).where(BillingPayment.invoice_id==invoice.id,BillingPayment.status=='pending'))
    resolve(manager,invoice.id,pending.id,BillingPaymentStatusUpdate(status='settled',reason='Verified bank reference'),actor,{})
    assert journey.confirmation(a.id,actor)['serial_confirmed']
    assert report._sum(BillingPayment.amount,BillingPayment,branch_id=actor.branch_id)==500
    assert BillingOperations(db).cash_balance(actor)['expected_amount']==200


def test_http_initial_payment_atomicity_and_retry(db):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import get_db
    from app.dependencies.auth import get_current_user
    actor,manager,invoice,body=invoice_fixture(db)
    original=app.dependency_overrides.copy()
    app.dependency_overrides[get_db]=lambda:db
    app.dependency_overrides[get_current_user]=lambda:actor
    try:
        with TestClient(app) as client:
            payload=body.model_dump(mode='json');payload['request_id']=str(uuid4())
            payload['items'][0]['source_item_type']='billing_service'
            payload['items'][0]['source_item_id']=payload['items'][0]['billing_service_id']
            payload['initial_payments']=[{'amount':200,'payment_method':'cash'},{'amount':200,'payment_method':'card','reference_number':'INITIAL-CARD','status':'settled'}]
            response=client.post('/api/v1/billing/invoices',json=payload)
            assert response.status_code==200,response.text
            saved=response.json();assert Decimal(saved['paid_amount'])==400
            again=client.post('/api/v1/billing/invoices',json=payload)
            assert again.status_code==200,again.text
            assert again.json()['id']==saved['id'] and len(again.json()['payments'])==2
            payload['initial_payments'][0]['amount']=100
            assert client.post('/api/v1/billing/invoices',json=payload).status_code==409
            bad=body.model_copy(update={'request_id':uuid4(),'initial_payments':[BillingPaymentCreate(amount=500,payment_method='cash')]})
            with pytest.raises(AppException):
                with db.begin_nested():
                    from app.modules.billing.router import create_billing_invoice
                    create_billing_invoice(bad,{},actor,db)
            assert db.scalar(select(BillingInvoice).where(BillingInvoice.request_id==bad.request_id)) is None
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(original)


def test_concurrent_batch_retry(database):
    from sqlalchemy.orm import Session
    from app.models.user import User
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy import text
    from app.models.base import Base
    schema='split_race_'+uuid4().hex
    with database.engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA {schema}'))
    engine=database.engine.execution_options(schema_translate_map={None:schema})
    Base.metadata.create_all(engine)
    try:
        with Session(engine,expire_on_commit=False) as connection:
            actor,manager,invoice,_=invoice_fixture(connection)
            actor_id,invoice_id=actor.id,invoice.id
            connection.commit()
        payload=BillingPaymentBatch(request_id=uuid4(),payments=[BillingPaymentCreate(amount=200,payment_method='cash'),BillingPaymentCreate(amount=200,payment_method='card',reference_number='RACE-CARD')])
        barrier=Barrier(2)
        def run(_):
            with Session(engine,expire_on_commit=False) as session:
                actor=session.get(User,actor_id);barrier.wait(timeout=10)
                result=batch(BillingServiceManager(session),invoice_id,payload,actor,{})
                return result.paid_amount
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,range(2)))
        assert results==[400,400]
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(BillingPayment).where(BillingPayment.invoice_id==invoice_id))==2
    finally:
        with database.engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))


def test_bank_account_validation_and_manual_confirmation(db):
    from app.models.accounting import BankAccount
    actor,manager,invoice,_=invoice_fixture(db)
    account=BankAccount(branch_id=actor.branch_id,account_name='Test receiving',bank_name='Test bank',account_number='TEST-ONLY')
    db.add(account);db.flush()
    with pytest.raises(AppException):
        manager.create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='bank_transfer',reference_number='BANK-MISSING'),actor,{})
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=400,payment_method='bank_transfer',bank_account_id=account.id,reference_number='BANK-VERIFIED',status='pending'),actor,{})
    assert invoice.paid_amount==0
    with pytest.raises(AppException):manager.create_payment(invoice.id,BillingPaymentCreate(amount=1,payment_method='cash'),actor,{})
    p=db.scalar(select(BillingPayment).where(BillingPayment.invoice_id==invoice.id))
    resolve(manager,invoice.id,p.id,BillingPaymentStatusUpdate(status='settled',reason='Bank statement verified'),actor,{})
    assert invoice.paid_amount==400
    assert p.payment_details['bank_account_id']==str(account.id)


def test_pending_refund_closed_invoice_and_invalid_cheque(db):
    from app.schemas.billing import BillingRefundCreate
    actor,manager,invoice,_=invoice_fixture(db)
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=200,payment_method='cash'),actor,{})
    manager.create_payment(invoice.id,BillingPaymentCreate(amount=200,payment_method='bangla_qr',reference_number='QR-REFUND'),actor,{})
    pending=db.scalar(select(BillingPayment).where(BillingPayment.invoice_id==invoice.id,BillingPayment.status=='pending'))
    with pytest.raises(AppException,match='settled'):manager.create_refund(invoice.id,BillingRefundCreate(amount=100,payment_id=pending.id,reason='Pending must not refund'),actor,{})
    resolve(manager,invoice.id,pending.id,BillingPaymentStatusUpdate(status='failed',reason='Transfer was cancelled'),actor,{})
    with pytest.raises(AppException,match='bank name and date'):manager.create_payment(invoice.id,BillingPaymentCreate(amount=200,payment_method='cheque',reference_number='CHEQUE-MISSING'),actor,{})
    invoice.status='void';db.flush()
    with pytest.raises(AppException,match='closed'):manager.create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='cash'),actor,{})
