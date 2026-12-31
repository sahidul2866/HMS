from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import require_any_permissions
from app.modules.diagnostic_workflow.service import DiagnosticWorkflowService
from app.schemas.diagnostic_workflow import SamplePatientRead, SampleLabelRequest, SampleLabelRead
from app.schemas.diagnostic_workflow import DeliveryLookupRead, ReportDeliveryCreate, ReportDeliveryRead, ReportDeliveryStatsRead, SampleActionCreate, SampleCollectionCreate, SampleCollectionItemRead, SampleCollectionLookupRead, SampleCollectionStatsRead

router = APIRouter(prefix="/diagnostic-workflow", tags=["Diagnostic workflow"])


@router.get("/samples", response_model=list[SampleCollectionItemRead], dependencies=[Depends(require_any_permissions("laboratory.view", "laboratory.manage"))])
def list_samples(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).list_sample_worklist(user)


@router.get("/samples/patients", response_model=list[SamplePatientRead], dependencies=[Depends(require_any_permissions("laboratory.view", "laboratory.manage"))])
def suggest_patients(query: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).suggest_patients(query, user)


@router.post("/samples/labels", response_model=list[SampleLabelRead], dependencies=[Depends(require_any_permissions("laboratory.manage"))])
def sample_labels(payload: SampleLabelRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).sample_labels(payload, user)


@router.get("/samples/lookup", response_model=SampleCollectionLookupRead, dependencies=[Depends(require_any_permissions("laboratory.view", "laboratory.manage"))])
def lookup_samples(query: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).lookup_samples(query, user)


@router.get("/samples/stats", response_model=SampleCollectionStatsRead, dependencies=[Depends(require_any_permissions("laboratory.view", "laboratory.manage"))])
def sample_collection_stats(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).sample_collection_stats(user)


@router.post("/samples", response_model=SampleCollectionItemRead, dependencies=[Depends(require_any_permissions("laboratory.manage"))])
def collect_sample(payload: SampleCollectionCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    service = DiagnosticWorkflowService(db)
    service.collect_sample(payload, user)
    row = next((item for item in service.list_sample_worklist(user) if item["lab_order_item_id"] == payload.lab_order_item_id), None)
    if not row:
        raise RuntimeError("Collected sample was not found after save")
    return row


@router.post("/samples/{sample_id}/label", response_model=SampleLabelRead, dependencies=[Depends(require_any_permissions("laboratory.manage", "laboratory.view"))])
def specimen_label(sample_id: UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).specimen_label(sample_id, user)


@router.post("/samples/{sample_id}/action", response_model=SampleCollectionItemRead, dependencies=[Depends(require_any_permissions("laboratory.manage"))])
def update_sample(sample_id: UUID, payload: SampleActionCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    service = DiagnosticWorkflowService(db)
    service.update_sample(sample_id, payload, user)
    row = next((item for item in service.list_sample_worklist(user) if item["id"] == sample_id), None)
    if not row:
        raise RuntimeError("Sample was not found after update")
    return row


@router.post("/deliveries", response_model=ReportDeliveryRead, dependencies=[Depends(require_any_permissions("report_delivery.complete", "billing.view", "laboratory.manage", "radiology.manage"))])
def deliver_report(payload: ReportDeliveryCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).deliver_report(payload, user)


@router.get("/deliveries/lookup", response_model=DeliveryLookupRead, dependencies=[Depends(require_any_permissions("report_delivery.lookup", "billing.view", "laboratory.view", "radiology.view"))])
def lookup_delivery(query: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).lookup_delivery(query, user)


@router.get("/deliveries/stats", response_model=ReportDeliveryStatsRead, dependencies=[Depends(require_any_permissions("report_delivery.lookup", "billing.view"))])
def report_delivery_stats(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return DiagnosticWorkflowService(db).report_delivery_stats(user)
