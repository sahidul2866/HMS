"""Diagnostics boundary over the shared investigation catalog and intake store."""
from uuid import uuid4
from sqlalchemy import select
from app.models.encounter import OPDVisit
from app.core.exceptions import AppException
from app.core.licensing import domain_allowed
from app.models.pharmacy import PharmacyInvestigationSetting
from app.models.laboratory import LabOrder, LabOrderItem
from app.models.radiology import RadiologyOrder
from app.modules.auth.service import AuthService
from app.modules.pharmacy.service import PharmacyService


class DiagnosticsService(PharmacyService):
    def _assert_area(self, area, actor, *, write=False):
        if not domain_allowed(self.db, area):
            raise AppException(403, 'module_not_licensed', 'This diagnostic department is not licensed')
        permissions = AuthService(self.db).get_effective_permissions(actor)
        if not ({area+'.manage'} if write else {area+'.view', area+'.manage'}) & set(permissions):
            raise AppException(403, 'forbidden', 'This diagnostic department is not permitted for your account')

    def _visible_area(self, actor):
        permissions = set(AuthService(self.db).get_effective_permissions(actor))
        areas = [a for a in ['laboratory','radiology'] if domain_allowed(self.db,a) and {a+'.view',a+'.manage'} & permissions]
        if not areas:
            raise AppException(403, 'forbidden', 'No diagnostic department is available for your account')
        return areas[0] if len(areas)==1 else None

    def list_investigation_settings(self, actor, **kwargs):
        # OPD/Billing may read the external test catalog without local departments.
        if not (domain_allowed(self.db,'opd') or domain_allowed(self.db,'billing')):
            area = self._visible_area(actor)
            if kwargs.get('service_area'): self._assert_area(kwargs['service_area'],actor)
            elif area: kwargs['service_area']=area
        return super().list_investigation_settings(actor,**kwargs)

    def create_investigation_setting(self, payload, actor, context):
        self._assert_area(payload.service_area, actor, write=True)
        return super().create_investigation_setting(payload,actor,context)

    def get_investigation_setting(self, entity_id, actor):
        item = super().get_investigation_setting(entity_id,actor)
        self._assert_area(item.service_area,actor)
        return item

    def update_investigation_setting(self, entity_id, payload, actor, context):
        current = self.get_investigation_setting(entity_id,actor)
        self._assert_area(current.service_area,actor,write=True)
        self._assert_area(payload.service_area,actor,write=True)
        return super().update_investigation_setting(entity_id,payload,actor,context)

    def delete_investigation_setting(self, entity_id, actor, context):
        current = self.get_investigation_setting(entity_id,actor)
        self._assert_area(current.service_area,actor,write=True)
        return super().delete_investigation_setting(entity_id,actor,context)

    def list_investigations(self, actor, **kwargs):
        area=self._visible_area(actor)
        if kwargs.get('service_area'): self._assert_area(kwargs['service_area'],actor)
        elif area: kwargs['service_area']=area
        result=super().list_investigations(actor,**kwargs)
        # Mixed historical orders must not expose another department's lines.
        for order in result.items:
            order.items=[i for i in order.items if domain_allowed(self.db,i.service_area) and (area is None or i.service_area==area)]
        return result

    def _assert_order(self, order, actor, write=False):
        for line in order.items:
            self._assert_area(line.service_area,actor,write=write)

    def get_investigation(self, entity_id, actor):
        result=super().get_investigation(entity_id,actor)
        self._assert_order(result,actor)
        return result

    def create_investigation(self, payload, actor, context):
        if not payload.patient_id:
            raise AppException(422,'diagnostic_patient_required','Select a registered patient for diagnostic intake')
        if payload.source_visit_id:
            visit = self.db.get(OPDVisit, payload.source_visit_id)
            if not visit or visit.patient_id != payload.patient_id or (actor.branch_id and visit.branch_id != actor.branch_id):
                raise AppException(403, 'diagnostic_patient_mismatch', 'The source visit must belong to the selected patient and branch')
        for line in payload.items:
            setting=self.db.get(PharmacyInvestigationSetting,line.setting_id)
            if not setting: raise AppException(404,'investigation_setting_not_found','Investigation setting not found')
            self._assert_area(setting.service_area,actor,write=True)
            if line.status not in {'ordered','pending'} or line.result_text:
                raise AppException(422,'diagnostic_result_workflow','Enter and verify findings in the clinical department worklist')
        return super().create_investigation(payload,actor,context)

    def update_investigation(self, entity_id, payload, actor, context):
        current=self.get_investigation(entity_id,actor)
        self._assert_order(current,actor,write=True)
        record=self.repository.get_investigation(entity_id)
        old={(line.setting_id,line.source_visit_order_id) for line in record.items}
        new={(line.setting_id,line.source_visit_order_id) for line in payload.items}
        if old != new or payload.patient_id != record.patient_id or payload.source_visit_id != record.source_visit_id:
            raise AppException(409,'diagnostic_worklist_managed','Create a new intake to change the patient or tests after clinical worklists are created')
        indexed={line.setting_id:line for line in record.items}
        for line in payload.items:
            existing=indexed[line.setting_id]
            if line.status != existing.status or line.result_text != existing.result_text or (line.fee is not None and line.fee != existing.fee):
                raise AppException(409,'diagnostic_worklist_managed','Enter findings and change clinical status in the laboratory or radiology worklist')
        for name in ['ordered_at','report_note','note','report_title','report_footer_note','printable_schema']:
            setattr(record,name,getattr(payload,name))
        record.updated_by=actor.id
        self._commit_and_log(actor=actor,action='diagnostics.intake.update',entity_type='diagnostic_intake',entity_id=str(record.id),detail={},context=context)
        return self._serialize_investigation(record)

    def delete_investigation(self, entity_id, actor, context):
        current=self.get_investigation(entity_id,actor)
        self._assert_order(current,actor,write=True)
        record=self.repository.get_investigation(entity_id)
        from app.models.billing import BillingInvoice, BillingInvoiceItem
        from app.models.billing_links import BillingItemLink
        billed=self.db.scalar(select(BillingInvoice.id).join(BillingInvoiceItem,BillingInvoiceItem.invoice_id==BillingInvoice.id)
            .join(BillingItemLink,BillingItemLink.invoice_item_id==BillingInvoiceItem.id)
            .where(BillingItemLink.source_entity_id.in_([line.lab_order_id or line.radiology_order_id for line in record.items]),
                   BillingItemLink.source_entity_type.in_(['lab_order','radiology_order']),BillingInvoice.status.not_in(['void','consolidated'])))
        if billed: raise AppException(409,'diagnostic_already_billed','Cancel or credit the linked invoice before cancelling diagnostic intake')
        for line in record.items:
            model=LabOrder if line.lab_order_id else RadiologyOrder
            identity=line.lab_order_id or line.radiology_order_id
            order=self.db.get(model,identity) if identity else None
            if order and order.status not in {'pending','cancelled'}:
                raise AppException(409,'diagnostic_work_started','Clinical work has started; retain the intake and its samples/results')
        for line in record.items:
            model=LabOrder if line.lab_order_id else RadiologyOrder
            identity=line.lab_order_id or line.radiology_order_id
            order=self.db.get(model,identity) if identity else None
            if order: order.status='cancelled';order.updated_by=actor.id
        return super().delete_investigation(entity_id,actor,context)

    def _prepare_investigation_worklists(self, investigation, actor):
        self.db.flush()
        for line in investigation.items:
            setting=self.db.get(PharmacyInvestigationSetting,line.setting_id)
            source=line.source_visit_order
            # Reuse an existing OPD handoff instead of creating duplicate work.
            existing=getattr(source,'lab_order_id' if setting.service_area=='laboratory' else 'radiology_order_id',None) if source else None
            model=LabOrder if setting.service_area=='laboratory' else RadiologyOrder
            order=self.db.get(model,existing) if existing else None
            if order is None:
                order=model(id=uuid4(),branch_id=investigation.branch_id,patient_id=investigation.patient_id,
                            visit_id=investigation.source_visit_id,order_number=('LAB-' if model is LabOrder else 'RAD-')+uuid4().hex[:24].upper(),status='pending',created_by=actor.id,updated_by=actor.id)
                if model is RadiologyOrder: order.study_description=setting.test_name
                self.db.add(order);self.db.flush()
                if model is LabOrder:
                    self.db.add(LabOrderItem(order_id=order.id,test_name=setting.test_name,specimen_type=(setting.specimen_type or '')[:60] or None,quantity=1,unit_price=line.fee,reference_range_text=setting.normal_range,unit=setting.unit,created_by=actor.id,updated_by=actor.id))
                if source:
                    setattr(source,'lab_order_id' if model is LabOrder else 'radiology_order_id',order.id)
            setattr(line,'lab_order_id' if model is LabOrder else 'radiology_order_id',order.id)

    def invoice_investigation(self, entity_id, actor, context):
        from app.modules.licensing.service import LicenseService
        from app.modules.billing.service import BillingServiceManager
        from app.schemas.billing import BillingInvoiceCreate, BillingInvoiceItemCreate
        from app.models.billing import BillingInvoice, BillingInvoiceItem
        from app.models.billing_links import BillingItemLink
        from app.modules.support_posting.service import lock_branch
        LicenseService(self.db).assert_module('M10')
        lock_branch(self.db,actor)
        current=self.get_investigation(entity_id,actor)
        record=self.repository.get_investigation(entity_id)
        existing=self.db.scalar(select(BillingInvoice).join(BillingInvoiceItem,BillingInvoiceItem.invoice_id==BillingInvoice.id)
            .join(BillingItemLink,BillingItemLink.invoice_item_id==BillingInvoiceItem.id)
            .where(BillingItemLink.source_entity_id.in_([line.lab_order_id or line.radiology_order_id for line in record.items]),
                   BillingItemLink.source_entity_type.in_(['lab_order','radiology_order']),BillingInvoice.status.not_in(['void','consolidated'])))
        if existing: return existing
        billing=BillingServiceManager(self.db)
        billing.list_services(actor)
        lines=[]
        for item in record.items:
            setting=self.db.get(PharmacyInvestigationSetting,item.setting_id)
            config=billing.repository.find_item_config_by_source(setting.service_area,setting.id,actor.branch_id)
            if not config: raise AppException(422,'diagnostic_service_missing','Configure the diagnostic test fee before billing')
            identity=item.lab_order_id or item.radiology_order_id
            if not identity: raise AppException(409,'diagnostic_worklist_missing','This legacy intake has no linked clinical worklist')
            lines.append(BillingInvoiceItemCreate(billing_service_id=config.id,quantity=1,source_record_type='lab_order' if item.lab_order_id else 'radiology_order',source_record_id=identity))
        return billing.create_invoice(BillingInvoiceCreate(patient_id=record.patient_id,source_module='diagnostics',
            discount_amount=record.discount_amount or None,discount_reason=record.note if record.discount_amount else None,
            note='Diagnostic intake '+record.investigation_number,items=lines),actor,context)
