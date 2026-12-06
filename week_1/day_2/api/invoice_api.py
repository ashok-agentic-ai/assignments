from fastapi import FastAPI

app = FastAPI()

@app.get("/invoices")
def get_invoices():
    return read_csv_file(filePath="data/invoices.csv")

def read_csv_file(filePath):
    invoices = []
    import csv
    with open(filePath, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        invoices = [row for row in reader]
    return invoices