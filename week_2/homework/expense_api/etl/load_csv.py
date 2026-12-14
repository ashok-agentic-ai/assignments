from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

EXPENSE_API_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = EXPENSE_API_ROOT / "data" / "expenses.csv"
DEFAULT_JSON_PATH = EXPENSE_API_ROOT / "data" / "expenses.json"


def load_csv_to_json(
    csv_path: Path = DEFAULT_CSV_PATH,
    json_path: Path = DEFAULT_JSON_PATH,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read expenses.csv, validate/deduplicate rows, write expenses.json, and return results."""
    loaded: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    skipped_ids: list[str] = []

    with open(csv_path, mode="r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            raw_id = (row.get("id") or "").strip()
            raw_amount = (row.get("amount") or "").strip()

            try:
                expense_id = int(raw_id)
                amount = float(raw_amount)
            except ValueError:
                skipped_ids.append(raw_id or "UNKNOWN")
                continue

            if amount <= 0 or expense_id in seen_ids:
                skipped_ids.append(str(expense_id))
                continue

            seen_ids.add(expense_id)
            raw_employee = (row.get("employee") or "").strip()
            employee: str | None = raw_employee if raw_employee else None
            category = (row.get("category") or "").strip()

            loaded.append(
                {
                    "id": expense_id,
                    "employee": employee,
                    "category": category,
                    "amount": amount,
                    "status": "PENDING",
                }
            )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, mode="w", encoding="utf-8") as json_file:
        json.dump(loaded, json_file, indent=2)

    return loaded, skipped_ids


def main() -> None:
    loaded, skipped_ids = load_csv_to_json()
    skipped_list = ", ".join(skipped_ids)
    print(f"Loaded {len(loaded)}, skipped {len(skipped_ids)} (ids {skipped_list})")


if __name__ == "__main__":
    main()
