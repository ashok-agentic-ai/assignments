import csv
from pathlib import Path


def read_and_print_invoices(path: str = "data/invoices.csv") -> None:
    """Read invoices from a CSV file using a relative path and print all records."""
    csv_path = Path(path)

    with csv_path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            print(row)


def sum_filtered_invoices(path: str = "data/invoices.csv") -> float:
    """Return the sum of amounts > 50000 for vendors whose name contains 's'."""
    csv_path = Path(path)
    total = 0.0

    with csv_path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                amount = float(row.get("amount", "").strip())
                vendor_name = row.get("vendor_name", "")
                if amount > 50000 and "s" in vendor_name.lower():
                    total += amount
            except (ValueError, TypeError):
                continue

    return total


def append_invoice(new_record: dict, path: str = "data/invoices.csv") -> list[dict]:
    """Read all existing records and append a new invoice record at the end of the CSV."""
    csv_path = Path(path)

    with csv_path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        fieldnames = reader.fieldnames or list(new_record.keys())
        records = list(reader)

    records.append(new_record)

    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return records


if __name__ == "__main__":
    path = "data/invoices.csv"
    read_and_print_invoices(path)
    filtered_sum = sum_filtered_invoices(path)
    print(f"\nSum of filtered invoices (amount > 50000 and vendor has 's'): {filtered_sum}")

    new_record = {
        "invoice_id": "INV-116",
        "vendor_name": "SAP Systems",
        "amount": 135000,
        "status": "PENDING",
    }
    append_invoice(new_record, path)
    print(f"\nAppended new record: {new_record}")
    read_and_print_invoices(path)

