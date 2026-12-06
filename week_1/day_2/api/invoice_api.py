from fastapi import FastAPI, HTTPException, status

app = FastAPI()

filePath = "data/invoices.csv"

@app.get("/invoices")
def get_invoices():
    return read_csv_file(filePath)

@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: str):
    invoices = read_csv_file(filePath)
    for invoice in invoices:
        if (invoice['invoice_id']) == invoice_id:
            return invoice
        else:
            return {"error": "Invoice Not found"}

@app.post("/invoices", status_code=status.HTTP_200_OK)
def write_invoice(invoice: dict):
    try:
        invoices = read_csv_file(filePath)
        write_csv_file(invoice)
        return {
            "status": "200 OK",
            "message": "Invoice added successfully",
            "invoices": invoice,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to write invoice: {exc}",
        )

@app.delete("/invoices/{invoice_id}")
def write_invoice(invoice_id: str):
    try:
        invoices = read_csv_file(filePath)
        remove_from_csv_file(invoice_id)
        return {
            "status": "200 OK",
            "message": "Invoice deleted successfully",
            "invoice_id": invoice_id,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete invoice: {exc}",
        )

def read_csv_file(filePath):
    invoices = []
    import csv
    with open(filePath, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        invoices = [row for row in reader]
    return invoices

def write_csv_file(invoice):
    try:
        import csv
        fieldnames = ["invoice_id", "vendor_name", "amount", "status"]
        with open(filePath, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writerow(invoice)
    except Exception:
        raise

def remove_from_csv_file(invoice_id: str):
    try:
        import csv

        invoices = read_csv_file(filePath)
        remaining_invoices = [
            row for row in invoices if row.get("invoice_id") != invoice_id
        ]

        if len(remaining_invoices) == len(invoices):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice '{invoice_id}' not found",
            )

        fieldnames = ["invoice_id", "vendor_name", "amount", "status"]
        with open(filePath, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(remaining_invoices)
    except Exception:
        raise
