"""Shared invoice line allocation used by API serialization and refunds."""

from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID


def money(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def net_line_amounts(invoice) -> dict[UUID, Decimal]:
    lines = sorted((item for item in invoice.items if item.is_active), key=lambda item: str(item.id))
    if not lines:
        return {}
    if all(getattr(item, "financial_snapshot", None) and "invoice_discount_amount" in item.financial_snapshot for item in lines):
        return {item.id: money(item.line_total - Decimal(item.financial_snapshot["invoice_discount_amount"])) for item in lines}
    total_base = sum((Decimal(item.line_total or 0) for item in lines), Decimal("0"))
    remaining_discount = money(invoice.invoice_discount_amount or 0)
    allocated = Decimal("0.00")
    amounts: dict[UUID, Decimal] = {}
    for index, item in enumerate(lines):
        if index == len(lines) - 1:
            amount = money(invoice.total_amount - allocated)
        else:
            share = money((invoice.invoice_discount_amount or 0) * item.line_total / total_base) if total_base else Decimal("0.00")
            share = min(share, remaining_discount, item.line_total)
            remaining_discount -= share
            amount = money(item.line_total - share)
        amounts[item.id] = amount
        allocated += amount
    return amounts
