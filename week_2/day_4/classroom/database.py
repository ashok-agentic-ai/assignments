
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    """Return a new psycopg2 connection using DATABASE_URL from .env."""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set in environment or .env")
    return psycopg2.connect(url)


if __name__ == "__main__":

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT invoice_id, vendor, amount, status, approval "
                "FROM invoices ORDER BY invoice_id"
            )
            rows = cursor.fetchall()
            for row in rows:
                print(row)




