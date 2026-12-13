"""Diagnostics works independently; adding Billing restores payment controls."""
from uuid import uuid4
import pytest
from test_opd_workflow_integration import database, db, seed
from test_hospital_licensing import signing_keys, signed_token
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.laboratory import LabOrder, LabOrderItem
from app.models.radiology import RadiologyOrder
from app.modules.licensing.service import LicenseService
from app.modules.laboratory.service import LaboratoryService
from app.modules.radiology.service import RadiologyService
from app.modules.diagnostic_workflow.service import DiagnosticWorkflowService
from app.schemas.encounter import ClinicalInvestigationResultUpdate
from app.schemas.diagnostic_workflow import ReportDeliveryCreate


@pytest.mark.parametrize('modules', [['M16'], ['M18'], ['M16','M18'], ['M08','M16'], ['M10','M16','M18']])
def test_diagnostic_delivery_combinations(db, signing_keys, monkeypatch, modules):
    actor, _, patient, _ = seed(db)
    settings = get_settings()
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'hospital_id', str(uuid4()))
    monkeypatch.setattr(settings, 'license_public_key', signing_keys[1])
    LicenseService(db).activate(signed_token(signing_keys, settings, modules=modules), actor, {})
    for model, service in [(LabOrder,LaboratoryService), (RadiologyOrder,RadiologyService)]:
        order = model(branch_id=actor.branch_id,patient_id=patient.id,order_number='COMBO-'+uuid4().hex[:12],status='pending')
        if model is RadiologyOrder: order.study_description='Combination study'
        db.add(order); db.flush()
        if model is LabOrder: db.add(LabOrderItem(order_id=order.id,test_name='Combination test',quantity=1))
        db.commit()
        # Prepare data in both departments to ensure unlicensed data does not leak.
        monkeypatch.setattr(settings,'license_enforcement',False)
        service(db).update_result(order.id,ClinicalInvestigationResultUpdate(status='verified',result_text='Verified test findings'),actor,{})
        monkeypatch.setattr(settings,'license_enforcement',True)
    workflow = DiagnosticWorkflowService(db)
    lookup = workflow.lookup_delivery(str(patient.id), actor)
    assert len(lookup['reports']) == len(set(modules)&{'M16','M18'})
    for report in lookup['reports']:
        if 'M10' in modules:
            assert not report.report_release_allowed
            assert report.report_release_status == 'payment_due'
            with pytest.raises(AppException):
                workflow.deliver_report(ReportDeliveryCreate(patient_id=patient.id,report_number=report.report_number,report_type=report.report_type,lab_order_id=report.lab_order_id,radiology_order_id=report.radiology_order_id,delivered_to='Test receiver'),actor)
        else:
            assert report.report_release_allowed and report.report_release_status == 'ready'
            payload = ReportDeliveryCreate(patient_id=patient.id,report_number=report.report_number,report_type=report.report_type,lab_order_id=report.lab_order_id,radiology_order_id=report.radiology_order_id,delivered_to='Test receiver')
            delivery = workflow.deliver_report(payload, actor)
            assert delivery.invoice_id is None and delivery.status == 'delivered'
            assert workflow.deliver_report(payload, actor).id == delivery.id
    if 'M10' not in modules:
        with pytest.raises(AppException) as error:
            workflow.deliver_report(ReportDeliveryCreate(patient_id=patient.id,report_number='FORGED-REPORT',report_type='laboratory',lab_order_id=uuid4(),delivered_to='Test receiver'),actor)
        assert error.value.code == ('report_not_ready' if 'M16' in modules else 'module_not_licensed')


@pytest.mark.parametrize('modules', [['M16'], ['M18'], ['M16','M18']])
def test_diagnostic_intake_creates_department_work_and_delivers(db, signing_keys, monkeypatch, modules):
    from datetime import date
    from app.modules.diagnostics.service import DiagnosticsService
    from app.schemas.pharmacy import PharmacyInvestigationSettingCreate, PharmacyInvestigationCreate, PharmacyInvestigationItemWrite
    from app.models.pharmacy import PharmacyInvestigationItem
    from sqlalchemy import select
    actor, _, patient, _ = seed(db)
    settings=get_settings()
    monkeypatch.setattr(settings,'license_enforcement',True)
    monkeypatch.setattr(settings,'hospital_id',str(uuid4()))
    monkeypatch.setattr(settings,'license_public_key',signing_keys[1])
    LicenseService(db).activate(signed_token(signing_keys,settings,modules=modules),actor,{})
    diagnostics=DiagnosticsService(db)
    for code, area, service, model in [('M16','laboratory',LaboratoryService,LabOrder),('M18','radiology',RadiologyService,RadiologyOrder)]:
        payload=PharmacyInvestigationSettingCreate(category_name='Test category',test_name='Intake '+area,code='TEST-'+code,service_area=area,fee=100)
        if code not in modules:
            with pytest.raises(AppException):diagnostics.create_investigation_setting(payload,actor,{})
            continue
        setting=diagnostics.create_investigation_setting(payload,actor,{})
        intake=diagnostics.create_investigation(PharmacyInvestigationCreate(patient_id=patient.id,ordered_at=date.today(),items=[PharmacyInvestigationItemWrite(setting_id=setting.id)]),actor,{})
        line=db.scalar(select(PharmacyInvestigationItem).where(PharmacyInvestigationItem.investigation_id==intake.id))
        identity=line.lab_order_id if area=='laboratory' else line.radiology_order_id
        assert identity and db.get(model,identity).patient_id==patient.id
        assert any(r.order_id==identity for r in service(db).list_worklist(actor))
        if area=='laboratory':
            workflow=DiagnosticWorkflowService(db)
            work=workflow.list_sample_worklist(actor)
            assert any(r['lab_order_id']==identity for r in work)
        service(db).update_result(identity,ClinicalInvestigationResultUpdate(status='verified',result_text='Intake to delivery verified'),actor,{})
        ready=next(r for r in DiagnosticWorkflowService(db).lookup_delivery(str(patient.id),actor)['reports'] if r.order_id==identity)
        delivery=DiagnosticWorkflowService(db).deliver_report(ReportDeliveryCreate(patient_id=patient.id,report_type=ready.report_type,report_number=ready.report_number,lab_order_id=ready.lab_order_id,radiology_order_id=ready.radiology_order_id,delivered_to='Test receiver'),actor)
        assert delivery.status=='delivered' and delivery.invoice_id is None


def test_billing_diagnostics_intake_reuses_worklist_and_requires_payment(db, signing_keys, monkeypatch):
    from datetime import date
    from sqlalchemy import select, func
    from app.modules.diagnostics.service import DiagnosticsService
    from app.modules.billing.service import BillingServiceManager
    from app.schemas.pharmacy import PharmacyInvestigationSettingCreate, PharmacyInvestigationCreate, PharmacyInvestigationItemWrite
    from app.schemas.billing import BillingPaymentCreate
    from app.models.pharmacy import PharmacyInvestigationItem
    actor, _, patient, _=seed(db)
    settings=get_settings()
    monkeypatch.setattr(settings,'license_enforcement',True)
    monkeypatch.setattr(settings,'hospital_id',str(uuid4()))
    monkeypatch.setattr(settings,'license_public_key',signing_keys[1])
    LicenseService(db).activate(signed_token(signing_keys,settings,modules=['M10','M16']),actor,{})
    service=DiagnosticsService(db)
    setting=service.create_investigation_setting(PharmacyInvestigationSettingCreate(category_name='Lab tests',test_name='Linked diagnostic test',code='LINKED-LAB',service_area='laboratory',fee=100),actor,{})
    intake=service.create_investigation(PharmacyInvestigationCreate(patient_id=patient.id,ordered_at=date.today(),items=[PharmacyInvestigationItemWrite(setting_id=setting.id)]),actor,{})
    line=db.scalar(select(PharmacyInvestigationItem).where(PharmacyInvestigationItem.investigation_id==intake.id))
    identity=line.lab_order_id
    invoice=service.invoice_investigation(intake.id,actor,{})
    assert service.invoice_investigation(intake.id,actor,{}).id==invoice.id
    with pytest.raises(AppException) as error:service.delete_investigation(intake.id,actor,{})
    assert error.value.code=='diagnostic_already_billed'
    assert invoice.total_amount==100 and db.scalar(select(func.count()).select_from(LabOrder))==1
    LaboratoryService(db).update_result(identity,ClinicalInvestigationResultUpdate(status='verified',result_text='Linked report findings'),actor,{})
    workflow=DiagnosticWorkflowService(db)
    report=workflow.lookup_delivery(str(patient.id),actor)['reports'][0]
    assert not report.report_release_allowed and report.invoice_id==invoice.id
    payload=ReportDeliveryCreate(invoice_id=invoice.id,patient_id=patient.id,report_type=report.report_type,report_number=report.report_number,lab_order_id=identity,delivered_to='Receiver')
    with pytest.raises(AppException) as error:workflow.deliver_report(payload,actor)
    assert error.value.code=='report_payment_due'
    BillingServiceManager(db).create_payment(invoice.id,BillingPaymentCreate(amount=100,payment_method='cash'),actor,{})
    assert workflow.lookup_delivery(str(patient.id),actor)['reports'][0].report_release_allowed
    with pytest.raises(AppException) as error:
        workflow.deliver_report(payload.model_copy(update={'report_number':'FORGED-REFERENCE'}),actor)
    assert error.value.code=='report_not_ready'
    assert workflow.deliver_report(payload,actor).status=='delivered'
