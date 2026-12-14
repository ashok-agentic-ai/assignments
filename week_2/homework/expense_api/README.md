# Expense Claims API (Week 2 Homework)

Layered FastAPI + PostgreSQL REST service for managing company expense claims with a CSV-to-JSON-to-PostgreSQL ETL pipeline.

## Setup

```powershell
# 1. Install dependencies (from repo root with .venv activated)
pip install -r week_2\homework\expense_api\requirements.txt

# 2. Configure PostgreSQL connection
Copy-Item week_2\homework\expense_api\.env.example week_2\homework\expense_api\.env
# Edit .env with your PostgreSQL password for expensedb
```

## Database & ETL Pipeline

1. Create database and table in `psql` (or pgAdmin):
   ```sql
   CREATE DATABASE expensedb;
   \c expensedb
   \i week_2/homework/expense_api/data/schema.sql
   ```
   > GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO fde_user;
   > ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO fde_user;
   > ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO fde_user;
   
2. Transform `data/expenses.csv` → `data/expenses.json`:
   ```powershell
   cd week_2\homework\expense_api
   python etl/load_csv.py
   # Expected: Loaded 13, skipped 3 (ids 9, 10, 5)
   ```
3. Seed PostgreSQL (idempotent):
   ```powershell
   python etl/seed_db.py
   ```

## Run the API Server

```powershell
cd week_2\homework\expense_api
uvicorn main:app --reload
```

- **Swagger UI:** `http://localhost:8000/docs`

## Run Tests

```powershell
# From repo root:
pytest -v week_2/homework/expense_api/tests/
```

## Endpoints

| Method | Path | Description | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/expenses` | List all expenses with `approval` (optional `?approval=`) | `200 OK` |
| `GET` | `/expenses/{id}` | Get one expense with `approval` | `200 OK`, `404` |
| `POST` | `/expenses` | Create expense (returns with `approval`) | `200 OK`, `400`, `422` |
| `PUT` | `/expenses/{id}` | *(Bonus)* Replace editable fields | `200 OK`, `404`, `422` |
| `DELETE` | `/expenses/{id}` | Delete expense (`{"deleted": id}`) | `200 OK`, `404` |
| `GET` | `/summary` | Total claims, total amount, counts by approval, sums by category | `200 OK` |
