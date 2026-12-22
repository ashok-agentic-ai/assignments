from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = BACKEND_ROOT / "schema.sql"

load_dotenv(BACKEND_ROOT / ".env")
load_dotenv()


def get_connection() -> Any:
    """Return a psycopg v3 connection configured with dict_row."""
    import psycopg
    from psycopg.rows import dict_row

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy back_end/.env.example to back_end/.env "
            "and configure your menu_explorer_db connection string."
        )
    return psycopg.connect(database_url, row_factory=dict_row)


def init_db() -> None:
    """Ensure the saved_meals table exists on startup using schema.sql."""
    ddl = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(ddl)
        conn.commit()
