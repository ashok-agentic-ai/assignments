from typing import Any

from models import Invoice
import repository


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


def get_all_invoices() -> list[dict[str, Any]]:
    """Return all invoices from PostgreSQL."""
    return repository.load_invoices()


def get_invoice_by_id(invoice_id: str) -> dict[str, Any] | None:
    """Return one invoice by invoice_id, or None if missing."""
    return repository.read_invoice(invoice_id)


def add_invoice(invoice: Invoice) -> dict[str, Any]:
    """Validate uniqueness, compute approval, persist to PostgreSQL, and return it."""
    if repository.read_invoice(invoice.invoice_id) is not None:
        raise ValueError(f"Invoice with invoice_id={invoice.invoice_id} already exists.")

    payload = {
        **invoice.model_dump(),
        "approval": determine_approval(invoice),
    }
    return repository.create_invoice(payload)


def modify_invoice(invoice_id: str, invoice: Invoice) -> dict[str, Any] | None:
    """Replace an existing invoice (preserving invoice_id), recompute approval, and persist."""
    payload = {
        **invoice.model_dump(),
        "invoice_id": invoice_id,
        "approval": determine_approval(invoice),
    }
    return repository.update_invoice(invoice_id, payload)


def patch_invoice(
    invoice_id: str,
    updates: dict[str, Any],
) -> dict[str, Any] | None:
    """Partially update an existing invoice, recompute approval, and persist."""
    existing = repository.read_invoice(invoice_id)
    if existing is None:
        return None

    merged = {**existing, **updates, "invoice_id": invoice_id}
    merged["approval"] = determine_approval(merged)
    validated = Invoice.model_validate(merged)
    return repository.update_invoice(invoice_id, validated.model_dump())


def remove_invoice(invoice_id: str) -> dict[str, Any] | None:
    """Delete an invoice by invoice_id and return the deleted record, or None if missing."""
    return repository.delete_invoice(invoice_id)
