from typing import Any

from fastapi import FastAPI, HTTPException, status

from models import Invoice, InvoicePatch
from service import (
    add_invoice,
    get_all_invoices,
    get_invoice_by_id,
    modify_invoice,
    patch_invoice,
    remove_invoice,
)

app = FastAPI(title="Invoice Approval API (PostgreSQL)")


@app.get("/invoices", status_code=status.HTTP_200_OK)
def get_invoices() -> list[dict[str, Any]]:
    """Return all invoices."""
    return get_all_invoices()


@app.get("/invoices/{invoice_id}", status_code=status.HTTP_200_OK)
def get_invoice(invoice_id: str) -> dict[str, Any]:
    """Return a single invoice by invoice_id, or 404 if missing."""
    invoice = get_invoice_by_id(invoice_id)
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with invoice_id={invoice_id} not found.",
        )
    return invoice


@app.post("/invoices", status_code=status.HTTP_200_OK)
def create_invoice(invoice: Invoice) -> dict[str, Any]:
    """Compute approval and save a new invoice; return 400 if invoice_id already exists."""
    try:
        return add_invoice(invoice)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@app.put("/invoices/{invoice_id}", status_code=status.HTTP_200_OK)
def replace_invoice(invoice_id: str, invoice: Invoice) -> dict[str, Any]:
    """Replace all fields of an existing invoice (preserving invoice_id); return 404 if missing."""
    updated = modify_invoice(invoice_id, invoice)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with invoice_id={invoice_id} not found.",
        )
    return updated


@app.patch("/invoices/{invoice_id}", status_code=status.HTTP_200_OK)
def update_invoice_partial(
    invoice_id: str,
    payload: InvoicePatch,
) -> dict[str, Any]:
    """Partially update an existing invoice and recompute approval; return 404 if missing."""
    updates = payload.model_dump(exclude_unset=True)
    updated = patch_invoice(invoice_id, updates)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with invoice_id={invoice_id} not found.",
        )
    return updated


@app.delete("/invoices/{invoice_id}", status_code=status.HTTP_200_OK)
def delete_invoice(invoice_id: str) -> dict[str, Any]:
    """Remove an invoice by invoice_id; return 404 if missing."""
    deleted = remove_invoice(invoice_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with invoice_id={invoice_id} not found.",
        )
    return {"message": f"Invoice {invoice_id} deleted", "deleted": deleted}
