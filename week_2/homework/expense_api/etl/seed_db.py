from __future__ import annotations

import json
import sys
from pathlib import Path

EXPENSE_API_ROOT = Path(__file__).resolve().parents[1]
if str(EXPENSE_API_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPENSE_API_ROOT))

from db.database import get_connection

DEFAULT_JSON_PATH = EXPENSE_API_ROOT / "data" / "expenses.json"


def seed_database(json_path: Path = DEFAULT_JSON_PATH) -> int:
    """Insert records from expenses.json into PostgreSQL idempotently."""
    with open(json_path, mode="r", encoding="utf-8") as json_file:
        records = json.load(json_file)

    insert_sql = """
        INSERT INTO expenses (id, employee, category, amount, status)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (id) DO NOTHING
    """

    inserted_count = 0
    with get_connection() as conn:
        with conn.cursor() as cursor:
            for record in records:
                cursor.execute(
                    insert_sql,
                    (
                        record["id"],
                        record.get("employee"),
                        record["category"],
                        record["amount"],
                        record.get("status", "PENDING"),
                    ),
                )
                inserted_count += cursor.rowcount
        conn.commit()

    return inserted_count


def main() -> None:
    inserted = seed_database()
    print(f"Seeded {inserted} new expense record(s) into PostgreSQL.")


if __name__ == "__main__":
    main()
