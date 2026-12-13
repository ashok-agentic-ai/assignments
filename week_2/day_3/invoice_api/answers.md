# Design Choices — `invoice_api` Architecture Answers

## 1. Why does `main.py` not call `open()` directly?

`main.py` is the **API / HTTP layer**. Its only responsibilities are defining routes (`GET`, `POST`, `DELETE`), accepting validated request bodies, calling the service/repository layers, and returning HTTP status codes (`200`, `400`, `404`, `422`).

Keeping all file I/O (`with open(...)`, `json.load`, `json.dump`, and `DATA_FILE`) inside `repository.py` gives three practical benefits:
- **Separation of concerns:** Route handlers stay small and readable without repeating file-path or JSON encoding logic in every endpoint.
- **Test isolation:** In `test/test_invoice_api.py`, we redirected all endpoints to a temporary JSON copy with a single line (`monkeypatch.setattr(repository, "DATA_FILE", isolated_json)`) without touching `main.py`.
- **Easy storage replacement:** Changing how or where invoices are stored does not require rewriting HTTP routes.

---

## 2. If the JSON file became a PostgreSQL database, which file would change? Which files would not?

### Files that **would change**:
- **`repository.py`** — Replace `open()`, `json.load()`, and `json.dump()` with PostgreSQL queries (e.g., via `psycopg` or SQLAlchemy) while keeping the same repository interface.
- **`test/test_invoice_api.py` (fixture only)** — Update the test fixture to point to a test database or mock repository instead of a temporary `invoices.json` file.

### Files that **would NOT change**:
- **`models.py`** — The Pydantic `Invoice` schema (`id`, `vendor`, `amount`, `status`) describes the data shape and is independent of the storage backend.
- **`service.py`** — Approval routing (`determine_approval`) and lookup logic (`find_invoice`) are pure Python business rules that know nothing about JSON or SQL.
- **`main.py`** — All FastAPI routes, status codes, and response payloads remain unchanged as long as the repository/service function signatures stay the same.

---

## 3. Where did the missing-vendor rule go, in `models.py` or `service.py`? Why?

The missing-vendor rule went in **`service.py`** (`determine_approval`), while `models.py` explicitly keeps `vendor: Optional[str] = None`.

### Why:
- **`models.py` handles structural / type validation** at the API boundary — rejecting malformed inputs like `amount: "abc"` or `amount: -5` immediately with `422 Unprocessable Entity`.
- **`service.py` handles business rules** — in this domain, an invoice without a vendor (such as `id: 7` in `data/invoices.json`) is still a valid record to store and inspect, and the business rule dictates it should receive `"approval": "INVALID"` rather than crashing or being rejected with `422`.
- Putting the rule in `models.py` would prevent vendorless invoices from even being parsed or saved; putting it in `service.py` lets the API return `200 OK` with `"approval": "INVALID"` so the team can see and resolve it.
