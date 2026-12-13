"""Shared, bounded loading for the laboratory and radiology worklists.

A worklist always contains every unfinished order. Finished orders (completed / verified /
cancelled) are capped to the newest ``finished_limit``; searching by patient, visit or test
reaches older ones on the server. Report-release (payment) status is resolved for the whole
page with one query instead of one query per order.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.billing import BillingInvoice, BillingInvoiceItem
from app.models.encounter import OPDVisit, OPDVisitOrder
from app.models.patient import Patient

FINISHED_STATUSES = ("completed", "verified", "cancelled")
DEFAULT_FINISHED_LIMIT = 500


def release_map(db: Session, opd_order_ids) -> dict[UUID, list[Decimal]]:
    """OPD order id -> due amounts of the non-void invoices that bill it."""
    ids = list({oid for oid in opd_order_ids if oid})
    dues: dict[UUID, list[Decimal]] = defaultdict(list)
    for start in range(0, len(ids), 5000):
        chunk = ids[start:start + 5000]
        rows = db.execute(
            select(BillingInvoiceItem.source_opd_visit_order_id, BillingInvoice.id, BillingInvoice.due_amount)
            .join(BillingInvoice, BillingInvoice.id == BillingInvoiceItem.invoice_id)
            .where(BillingInvoiceItem.source_opd_visit_order_id.in_(chunk), BillingInvoice.status != "void")
            .distinct()
        ).all()
        for order_id, _invoice_id, due in rows:
            dues[order_id].append(Decimal(due or 0))
    from app.models.billing_links import BillingItemLink
    for start in range(0, len(ids), 5000):
        rows = db.execute(select(BillingItemLink.source_entity_id, BillingInvoice.id, BillingInvoice.due_amount)
            .join(BillingInvoiceItem, BillingInvoiceItem.id == BillingItemLink.invoice_item_id)
            .join(BillingInvoice, BillingInvoice.id == BillingInvoiceItem.invoice_id)
            .where(BillingItemLink.source_entity_id.in_(ids[start:start+5000]),
                   BillingItemLink.source_entity_type.in_(['lab_order','radiology_order']),
                   BillingInvoice.status.not_in(['void','consolidated'])).distinct()).all()
        for order_id, invoice_id, due in rows: dues[order_id].append(Decimal(due or 0))
    return dues


def release_allowed(dues: dict[UUID, list[Decimal]], opd_order_ids) -> bool:
    found = [due for oid in opd_order_ids for due in dues.get(oid, [])]
    return bool(found) and all(due <= 0 for due in found)


def _text_filter(q: str | None, *columns):
    q = (q or "").strip()
    if len(q) < 2:
        return None
    pattern = f"%{q}%"
    return or_(*(column.ilike(pattern) for column in columns))


def load_worklist(
    db: Session,
    *,
    order_model,
    legacy_area: str,
    legacy_link_column,
    order_loaders: list,
    order_search_columns: list,
    branch_id=None,
    q: str | None = None,
    status: str | None = None,
    patient_id: UUID | None = None,
    finished_limit: int = DEFAULT_FINISHED_LIMIT,
):
    """Return (orders, legacy_opd_orders) for a worklist page."""
    patient_name = func.concat(Patient.first_name, " ", Patient.last_name)

    stmt = (
        select(order_model)
        .join(Patient, Patient.id == order_model.patient_id, isouter=True)
        .join(OPDVisit, OPDVisit.id == order_model.visit_id, isouter=True)
        .options(
            joinedload(order_model.patient),
            joinedload(order_model.visit),
            selectinload(order_model.admission),
            selectinload(order_model.source_visit_orders).load_only(OPDVisitOrder.id),
            *order_loaders,
        )
    )
    if branch_id:
        stmt = stmt.where(order_model.branch_id == branch_id)
    if status:
        stmt = stmt.where(order_model.status == status)
    if patient_id:
        stmt = stmt.where(order_model.patient_id == patient_id)
    text = _text_filter(q, Patient.patient_number, patient_name, OPDVisit.visit_number, *order_search_columns)
    if text is not None:
        stmt = stmt.where(text)

    legacy = (
        select(OPDVisitOrder)
        .join(OPDVisit, OPDVisit.id == OPDVisitOrder.visit_id)
        .join(Patient, Patient.id == OPDVisit.patient_id)
        .options(joinedload(OPDVisitOrder.visit).joinedload(OPDVisit.patient))
        .where(OPDVisitOrder.order_type == "investigation", OPDVisitOrder.service_area == legacy_area, legacy_link_column.is_(None))
    )
    if branch_id:
        legacy = legacy.where(OPDVisit.branch_id == branch_id)
    if status:
        legacy = legacy.where(OPDVisitOrder.status == status)
    if patient_id:
        legacy = legacy.where(OPDVisit.patient_id == patient_id)
    text = _text_filter(q, Patient.patient_number, patient_name, OPDVisit.visit_number, OPDVisitOrder.item_name)
    if text is not None:
        legacy = legacy.where(text)

    def bounded(query, status_column, created_column):
        active = list(db.scalars(query.where(status_column.not_in(FINISHED_STATUSES)).order_by(created_column.desc())).unique())
        finished = list(
            db.scalars(query.where(status_column.in_(FINISHED_STATUSES)).order_by(created_column.desc()).limit(finished_limit)).unique()
        )
        return active + finished

    orders = bounded(stmt, order_model.status, order_model.created_at)
    legacy_orders = bounded(legacy, OPDVisitOrder.status, OPDVisitOrder.created_at)
    return orders, legacy_orders

