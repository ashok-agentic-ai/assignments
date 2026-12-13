from typing import Any

from models import Invoice
from repository import load_invoices


def determine_approval(invoice: Invoice | dict[str, Any]) -> str:
    """Return the approval routing string for an invoice."""
    if isinstance(invoice, Invoice):
        vendor = invoice.vendor
        amount = invoice.amount
    else:
        vendor = invoice.get("vendor")
        amount = invoice.get("amount", 0)

    if vendor is None or str(vendor).strip() == "":
        return "INVALID"
    if amount > 100000:
        return "FINANCE_REVIEW"
    if amount >= 25000:
        return "MANAGER_REVIEW"
    return "STANDARD"


def find_invoice(
    invoices: list[dict[str, Any]] | None,
    invoice_id: int,
) -> dict[str, Any] | None:
    """Return the invoice matching invoice_id from invoices (loading via repository if None), or None."""
    records = load_invoices() if invoices is None else invoices
    for invoice in records:
        current_id = invoice.id if isinstance(invoice, Invoice) else invoice.get("id")
        if current_id == invoice_id:
            return invoice
    return None
