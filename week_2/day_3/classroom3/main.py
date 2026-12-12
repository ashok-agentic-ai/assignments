from fastapi import FastAPI, HTTPException, status

from models import Invoice
from service import append_invoice, get_address_by_invoice_id

app = FastAPI()


@app.get("/address/{id}")
def get_invoices(id: str):
    return get_address_by_invoice_id(id)


@app.post("/invoices", response_model=Invoice, status_code=status.HTTP_201_CREATED)
def create_invoice(invoice: Invoice) -> Invoice:
    try:
        return append_invoice(invoice)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc






