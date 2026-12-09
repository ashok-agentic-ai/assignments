---
name: fastapi-csv-service
description: >-
  Use this skill when scaffolding or implementing a layered FastAPI REST service
  backed by the shared Pydantic v2 CSVRepository (week_1/homework/filestore/storage/csv_repository.py),
  including DTO schemas, pure service-layer business rules, pytest TestClient suites,
  and Postman Collection v2.1 + cURL test artifacts.
---

# FastAPI + CSVRepository Layered Service Workflow

> **Antigravity Discovery Copy:** This skill is also installed at `.agents/skills/fastapi-csv-service/SKILL.md` so Antigravity discovers it automatically for workspace tasks.

## Architectural Invariants

1. **Strict Layer Separation:**
   - `schemas/` — Pydantic v2 models only (`ConfigDict(str_strip_whitespace=True, extra="forbid")`). Separate storage record model from `Create`, `Replace` (PUT), `Patch` (PATCH), action DTOs, and `Response` models.
   - `services/` — Pure domain logic and filtering. **Never import `fastapi` inside `services/`.**
   - `api/` — Thin `APIRouter` controllers delegating all work to `Service` via `Depends(...)`.
   - `main.py` — `create_app(csv_path: Path | None = None)` factory with FastAPI `lifespan` startup and global exception handlers mapping domain exceptions to HTTP status codes.
2. **Reuse Shared Persistence:**
   - Import `CSVRepository`, `RecordNotFoundError`, and `DuplicateRecordError` from `filestore.storage`.
   - Never re-implement CSV reading, atomic writing, or ID counter files inside an activity folder.
3. **Empty Startup & Restart Persistence:**
   - Initialize `CSVRepository` in FastAPI `lifespan` so the target CSV is auto-created empty (header only) if missing, and preserved across server restarts.
4. **PUT vs. PATCH Discipline:**
   - `PUT` DTO requires every editable field and preserves the server-managed ID.
   - `PATCH` DTO makes every editable field optional, extracts `payload.model_dump(exclude_unset=True)`, rejects explicit `null` values in `model_fields_set`, and validates cross-field rules on the merged record before writing.

## Step-by-Step Procedure

1. **Inspect existing `filestore` & reference activity:**
   - Review `week_1/homework/filestore/storage/csv_repository.py` and `week_1/homework/activity_1/` to stay consistent with naming, exception handling, and `sys.path` wiring.
2. **Create `schemas/<domain>_dto.py`:**
   - Define the storage record model matching the exact CSV header column order.
   - Use `StrictInt` for integer API inputs so floats/booleans are rejected with `422`.
3. **Create `services/exceptions.py` and `services/<domain>_service.py`:**
   - Raise `RecordNotFoundError` (`404`), `DuplicateRecordError` / `ConflictRuleError` (`409`), and `BusinessRuleError` (`400`) as required by the domain specification.
   - Ensure failed operations never mutate the CSV or burn durable IDs.
4. **Create `dependencies.py`, `api/<domain>_router.py`, and `main.py`:**
   - Wire `app.state.<domain>_service` inside `lifespan`.
   - Map all domain exceptions in global `@app.exception_handler(...)` functions.
5. **Create Automated Tests (`tests/test_<domain>_api.py`):**
   - Use `pytest` + `fastapi.testclient.TestClient` with `tmp_path` CSV files.
   - Always test: empty startup + restart persistence, all CRUD endpoints, query filters (AND logic), duplicate rejection (`409`), validation failures (`422`), stateful/conditional business rules (`400`/`409`), `PUT` vs `PATCH`, and `DELETE` (`204`) preserving the CSV header.
6. **Create Postman & cURL Test Suite (`postman/`):**
   - Generate a Postman Collection v2.1 JSON file with ordered requests, environment variable capture (`pm.environment.set`), `pm.test(...)` assertions, and cleanup deletes so runs are repeatable.
   - Generate a matching Postman Environment JSON file.
   - Generate a `<domain>_api_curls.txt` file with all variables resolved to concrete values ready for manual Postman **Import -> Send** execution.
7. **Create `README.md`:**
   - Include environment setup, `uvicorn` run command, `pytest` command, Postman/cURL instructions, endpoint table, and business rules summary.

## Verification Checklist

- [ ] All Python files compile cleanly (`python -m py_compile ...`).
- [ ] `pytest -v` passes for both the new activity suite and `filestore/tests/test_csv_repository.py`.
- [ ] Postman collection and environment JSON files parse cleanly with `json.load`.
- [ ] No pre-seeded CSV files are committed in `data/`; CSV auto-creates on startup.
