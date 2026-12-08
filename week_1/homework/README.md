Copy and paste the prompt below directly into **Antigravity IDE** to scaffold and continue building the project:

```markdown
We are building a reusable, type-safe Python CSV CRUD storage module powered by **Pydantic v2** that can be shared across multiple domain modules/APIs.

### Project Structure
```text
├──week_1
    ├──homework
        ├──filestore/
            ├── data/
            │   ├── inventory.csv
            │   ├── .inventory.counter
            │   ├── enrollments.csv
            │   └── .enrollments.counter
            ├── storage/
            │   ├── __init__.py
            │   ├── exceptions.py        # StorageError, RecordNotFoundError, DuplicateRecordError
            │   ├── id_generator.py      # IDGenerator ABC, DurableCounterGenerator, UUIDGenerator
            │   └── csv_repository.py    # Generic CSVRepository[T]
            ├── schemas/
            │   ├── __init__.py
            │   ├── inventory.py         # InventoryItem Pydantic model
            │   └── enrollment.py        # Enrollment Pydantic model
            └── tests/
                └── test_csv_repository.py
            ├── main_inventory.py        # methods testing for inventory scehma
            ├── main_enrollment.py			# methods testing for enrollment scehma

```

### Architecture & 10 Mandatory Requirements

1. **Startup initialization:** If the target CSV does not exist, auto-create it with the exact header row.
2. **Typed reads:** Read using `csv.DictReader` and coerce all CSV string values into Python types via `model.model_validate(row)`.
3. **Exact header order:** Write using `csv.DictWriter` with `fieldnames = list(model.model_fields.keys())`.
4. **No duplicate headers:** Never append an extra header row when inserting records.
5. **Consistent rewrites:** On create, update, or delete, rewrite the full CSV so disk state always matches API responses.
6. **Atomic writes:** Write to a `tempfile.NamedTemporaryFile` in the **same directory** as the target CSV, call `flush()` + `os.fsync()`, close, and swap via `os.replace()`. Clean up temp files on failure.
7. **Strict validation gate:** Never write to disk or advance the ID counter when Pydantic validation or unique-field checks fail. Let `pydantic.ValidationError` propagate natively.
8. **Collision-free IDs:** Use a pluggable `IDGenerator` with `peek_next_id()` (for pre-save validation) and `next_id()`. Default to `DurableCounterGenerator` backed by an atomically written `.{stem}.counter` sidecar file seeded from `max(existing_ids)` so IDs never collide after deletions or restarts. Also include `UUIDGenerator`.
9. **Concurrency documentation:** Document in `CSVRepository` that CSV storage lacks row-level locking/ACID transactions (risk of lost updates under concurrent API writes) and note production mitigations (advisory file locking for single-node apps; PostgreSQL or SQLite WAL behind the same repository interface for multi-instance production).
10. **Header preservation:** Keep the CSV header intact even when all rows are deleted.
11. **Generic uniqueness:** Support an optional `unique_fields: Iterable[str]` parameter on `CSVRepository` (case-insensitive for strings, excluding the current record's own ID on `update()`), raising `DuplicateRecordError` on violation.

---

### Target Schemas & Sample Data

#### Schema #1: `data/inventory.csv` (`InventoryItem`)

* **Header (exact order):** `product_id,product_name,category,unit_price,quantity,reorder_level`
* **Config:** `id_field="product_id"`, `str_strip_whitespace=True`, `extra="forbid"`, `product_id > 0`, non-empty strings, `unit_price >= 0`, `quantity >= 0`, `reorder_level >= 0`.
* **Sample Data:**
```csv
product_id,product_name,category,unit_price,quantity,reorder_level
201,Keyboard,Accessories,800,15,5
202,Mouse,Accessories,450,4,5
203,Monitor,Displays,9500,8,2

```



#### Schema #2: `data/enrollments.csv` (`Enrollment`)

* **Header (exact order):** `enrollment_id,student_name,email,course,fee_paid,status`
* **Config:** `id_field="enrollment_id"`, `unique_fields=["email"]`, `str_strip_whitespace=True`, `extra="forbid"`.
* **Rules:**
* Allowed `course` values and max total fees: `Python: 12000`, `Playwright: 15000`, `FastAPI: 10000`.
* Allowed `status` values: `Active`, `Completed`, `Cancelled`.
* Normalize `email` to lowercase and validate format.
* Cross-field validation: `0 <= fee_paid <= COURSE_FEES[course]`.
* Include a `balance_due` computed property (not written to CSV).


* **Sample Data:**
```csv
enrollment_id,student_name,email,course,fee_paid,status
101,Arun,arun@example.com,Python,12000,Active
102,Meena,meena@example.com,Playwright,15000,Active
103,Ravi,ravi@example.com,FastAPI,10000,Completed

```



### Next Steps for Us

1. Scaffold the folder structure, `storage/`, and `schemas/` modules.
2. Add a comprehensive `pytest` suite in `tests/test_csv_repository.py` covering both schemas and all 10 requirements (including restart/deletion ID persistence, failed validation not burning IDs, duplicate email rejection, and empty-table header preservation).
3. Wait for my instructions before adding FastAPI endpoints on top of these repositories.

```

<FollowUp label="Want me to draft the FastAPI router contract for both schemas to include in your next vibe-coding session?" query="Draft a clean FastAPI router contract and endpoint specification for both inventory.csv and enrollments.csv using the Pydantic CSVRepository."/>

```