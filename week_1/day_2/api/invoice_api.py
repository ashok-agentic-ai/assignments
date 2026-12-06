from fastapi import FastAPI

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

def read_csv_file(filePath):
    invoices = []
    import csv
    with open(filePath, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        invoices = [row for row in reader]
    return invoices