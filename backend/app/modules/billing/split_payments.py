"""Idempotency and validation helpers for billing payments and payment batches."""

import hashlib
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid5

from sqlalchemy import func, select, text

from app.core.exceptions import AppException
from app.models.billing import BillingInvoice, BillingPayment


def fingerprint(payload):
    exclude = {"request_id": True}
    if not getattr(payload, "additional_referrals", None):
        exclude["additional_referrals"] = True  # Preserve pre-referral retry hashes.
    # Retrying a pre-priority invoice must produce the original request hash.
    normal = {i: {"priority"} for i, line in enumerate(getattr(payload, "items", []))
              if getattr(line, "priority", None) == "normal"}
    if normal:
        exclude["items"] = normal
    return hashlib.sha256(payload.model_dump_json(exclude=exclude).encode()).hexdigest()


def lock_request(db, key):
    if key:
        lock_key = int.from_bytes(hashlib.sha256(str(key).encode()).digest()[:8], "big", signed=True)
        db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_key})


def pending_total(db, invoice_id, excluding=None):
    stmt = select(func.coalesce(func.sum(BillingPayment.amount), 0)).where(
        BillingPayment.invoice_id == invoice_id,
        BillingPayment.status == "pending",
    )
    if excluding:
        stmt = stmt.where(BillingPayment.id != excluding)
    return Decimal(db.scalar(stmt) or 0)


def payment_details(db, payload, invoice):
    if payload.payment_method == "cash":
        if payload.status != "settled":
            raise AppException(422, "cash_status", "Cash must be recorded as settled")
        if payload.cash_received is not None and payload.cash_received < payload.amount:
            raise AppException(422, "cash_tender", "Cash received must cover the cash payment")
    if payload.payment_method == "cheque" and (not payload.bank_name or not payload.cheque_date):
        raise AppException(422, "cheque_details", "Enter cheque bank name and date; choose pending until cleared")
    if payload.payment_method == "bank_transfer":
        from app.models.accounting import BankAccount

        bank = db.get(BankAccount, payload.bank_account_id) if payload.bank_account_id else None
        if not bank or not bank.is_active or bank.branch_id != invoice.branch_id:
            raise AppException(422, "bank_account_required", "Select an active bank account for this branch")
    return payload.model_dump(
        mode="json",
        include={"cash_received", "bank_account_id", "bank_name", "cheque_date", "transfer_date"},
    )


def batch(manager, invoice_id, payload, actor, context, commit=True):
    from app.modules.support_posting.service import lock_branch

    lock_branch(manager.db, actor)
    lock_request(manager.db, payload.request_id)
    digest = fingerprint(payload)
    for index, entry in enumerate(payload.payments):
        member = entry.model_copy(update={"request_id": uuid5(payload.request_id, str(index))})
        manager.create_payment(invoice_id, member, actor, context, commit=False, batch_hash=digest)
    if commit:
        manager.db.commit()
    return manager.get_invoice(invoice_id, actor)


def resolve(manager, invoice_id, payment_id, payload, actor, context):
    db = manager.db
    from app.modules.support_posting.service import lock_branch

    lock_branch(db, actor)
    db.execute(select(BillingInvoice.id).where(BillingInvoice.id == invoice_id).with_for_update())
    invoice = manager.get_invoice(invoice_id, actor)
    payment = db.get(BillingPayment, payment_id)
    if not payment or payment.invoice_id != invoice.id:
        raise AppException(404, "payment_not_found", "Payment not found")
    if payment.status == payload.status:
        return invoice
    if payment.status != "pending":
        raise AppException(409, "payment_final", "This payment already has a final status")
    if payload.status == "settled" and (invoice.status != "posted" or payment.amount > invoice.due_amount):
        raise AppException(409, "payment_not_settleable", "Invoice is closed or payment exceeds outstanding balance")
    payment.status = payload.status
    payment.updated_by = actor.id
    if payload.status == "settled":
        payment.settled_at = datetime.now(UTC)
        payment.received_at = payment.settled_at
        manager._settle_payment(invoice, payment, actor, context)
    from app.modules.audit.service import AuditService

    AuditService(db).log(
        user_id=actor.id,
        action="billing.payment.status",
        module="billing",
        entity_type="billing_payment",
        entity_id=str(payment.id),
        detail={"status": payload.status, "reason": payload.reason},
        context=context,
    )
    db.commit()
    return manager.get_invoice(invoice_id, actor)
