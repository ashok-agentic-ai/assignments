# Part G — Architecture & Design Answers

## 1. Row 7 has no employee. Pydantic accepts it and the chef marks it `INVALID`. Why is that split between the form and the chef?

Pydantic (`model/expense.py`) validates **structural / data-type integrity** at the API boundary so malformed inputs (like `amount="abc"` or `amount=-5`) are rejected immediately with `422`. A missing employee name is a **business-rule condition**, not a corrupt payload — allowing `employee: Optional[str] = None` lets the claim be stored and surfaced with `"approval": "INVALID"` by `services/expense_service.py` so finance can audit and resolve it rather than dropping the record silently.

---

## 2. If the company moved from PostgreSQL to another database next month, which files would change and which would stay the same?

- **Would change:** Only `db/database.py` (connection driver/URL), `db/repository.py` (queries/persistence implementation), and `etl/seed_db.py` (bulk loader), plus `requirements.txt` for the new DB driver.
- **Would stay the same:** `model/expense.py`, `services/expense_service.py`, `api/expense_router.py`, `main.py`, `etl/load_csv.py`, and all service/API tests — because they depend only on Python dicts/models and the repository interface, never on PostgreSQL.

---

## 3. Why do we write `WHERE id = %s` with a tuple, instead of putting the id inside the SQL string with an f-string?

Parameterized queries (`%s` placeholders with a tuple) send the SQL template and user values separately to PostgreSQL, which completely prevents **SQL injection** attacks even if malicious input is passed. They also let PostgreSQL handle type conversion/quoting safely and reuse prepared query execution plans.
