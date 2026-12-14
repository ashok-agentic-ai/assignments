from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

# ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
# load_dotenv(ENV_PATH)

load_dotenv()

def get_connection() -> Any:
    """Return a psycopg v3 connection configured with dict_row row_factory."""

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set."
        )
    return psycopg.connect(database_url, row_factory=dict_row)

if __name__ == "__main__":

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, employee, category, amount, status "
                "FROM expenses ORDER BY id"
            )
            rows = cursor.fetchall()
            for row in rows:
                print(row)
