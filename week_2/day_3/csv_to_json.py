import csv
import json
json_file_name = 'data/invoices.json'
csv_file_name = 'data/invoices.csv'

def read_from_csv(fileName):
    with open(fileName, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        data = list(reader)[:-1]
    return data

def write_to_json(data, fileName):
    with open(fileName, mode='w') as f:
        json.dump(data, f, indent=4)

data = read_from_csv(csv_file_name)

# write_to_json(data=data,fileName=json_file_name)

def read_from_json(fileName):
    with open(fileName, mode="r", encoding="utf-8") as file:
        invoices = json.load(file)
        for invoice in reversed(invoices):
            vendor = invoice.get("vendor_name", "UNKNOWN")
            raw_amount = invoice.get("amount")
            try:
                amount = int(raw_amount)
                print(vendor, amount)
            except (ValueError, TypeError) as exc:
                invoice_id = invoice.get("invoice_id", "UNKNOWN")
                print(f"Error [{invoice_id} - {vendor}]: invalid amount {raw_amount!r} ({exc})")
                continue

read_from_json(json_file_name)