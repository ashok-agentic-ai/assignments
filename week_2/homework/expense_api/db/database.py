from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ENV_PATH)
load_dotenv()


def get_connection() -> Any:
    """Return a psycopg v3 connection configured with dict_row row_factory."""
    import psycopg
    from psycopg.rows import dict_row

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and set your PostgreSQL URL."
        )
    return psycopg.connect(database_url, row_factory=dict_row)
