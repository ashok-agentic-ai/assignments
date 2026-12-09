# Activity 1: Course Enrollment Management API

FastAPI REST service for managing course enrollments with a clean separation between the **API layer** (`api/`), **business-logic service layer** (`services/`), and **CSV persistence** (reusing `week_1/homework/filestore/storage/csv_repository.py`).

On startup, `data/enrollments.csv` (and `.enrollments.counter`) is auto-created empty with the exact header row only if it does not already exist, and all data persists across server restarts.

---

## Use Stories Tested and Verified 

- [x] Create a valid enrollment. 
- [x] Reject a duplicate email.
- [x] Reject fee_paid greater than course fee.
- [x] List all enrollments.
- [x] Filter active FastAPI enrollments.
- [x] PUT updates all editable fields.
- [x] PATCH updates only fee_paid, leaving other fields unchanged.
- [x] Reject Completed status when full fee is not paid.
- [x] Reject reactivating a Cancelled enrollment.
- [x] DELETE an enrollment and confirm it no longer exists.

## Busines Rules Tested and Verified

Business rules:
- [x] student_name cannot be empty. 
- [x] email must have a valid email format and must be unique (case-insensitive) among all existing enrollment rows.
- [x] course must be one of the three allowed courses.
- [x] fee_paid must be a non-negative integer and must not exceed the selected course's total fee. 
- [x] New enrollments always start with status = Active.
- [x] An enrollment can be marked Completed only when fee_paid equals the full course fee.
- [x] A Cancelled enrollment cannot be changed back to Active or Completed.
- [x] Deleting an enrollment removes its row permanently from the CSV file.

---

[Screenshots](postman/outputs.md) of Verified outputs

---

## Project Structure

```text
week_1/homework/activity_1/
├── main.py                      # FastAPI app, startup lifespan, global exception handlers
├── dependencies.py              # CSVRepository & EnrollmentService wiring
├── api/
│   └── enrollments_router.py    # HTTP endpoints (thin layer)
├── schemas/
│   └── enrollment_dto.py        # Pydantic v2 DTOs & storage model
├── services/
│   ├── enrollment_service.py    # Business rules & AND-combined filtering
│   └── exceptions.py            # BusinessRuleError
├── data/                        # Runtime CSV store (auto-created on startup)
├── tests/
│   └── test_enrollment_api.py   # Pytest + FastAPI TestClient suite
└── postman/
    ├── course_enrollment_api.postman_collection.json
    ├── course_enrollment_api.postman_environment.json
    └── course_enrollment_api_curls.txt
```

---

## Environment Setup

From the repository root (`c:\workspace\testleaf\fde\assignments`):

```powershell
# 1. Create and activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r week_1\homework\requirements.txt
```

---

## Run Commands

### 1. Start the FastAPI Server

Run from `week_1\homework`:

```powershell
cd week_1\homework
uvicorn activity_1.main:app --port 8001 --reload
```

- **Base URL:** `http://localhost:8001`
- **Swagger UI:** `http://localhost:8001/docs`
- **ReDoc:** `http://localhost:8001/redoc`

### 2. Run Automated Tests (`pytest`)

Run from the repository root:

```powershell
pytest -v week_1/homework/activity_1/tests/test_enrollment_api.py week_1/homework/filestore/tests/test_csv_repository.py
```

### 3. Test with Postman

- **Collection Runner (automated):** Import `postman/course_enrollment_api.postman_collection.json` and `postman/course_enrollment_api.postman_environment.json`, select the **Course Enrollment API - Local** environment, and run the collection.
- **Manual one-by-one (cURL import):** Copy any `curl` command from `postman/course_enrollment_api_curls.txt`, click **Import** in Postman, paste, and click **Send**.

---

## Endpoint Summary

| Method | Endpoint | Description | Query Params / Body | Responses |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/enrollments` | List enrollments with optional AND filters | `course`, `status`, `search` (case-insensitive partial `student_name`) | `200 OK`, `422` |
| `GET` | `/enrollments/{enrollment_id}` | Retrieve a single enrollment by ID | — | `200 OK`, `404 Not Found` |
| `POST` | `/enrollments` | Create a new `Active` enrollment (server-generated ID) | `student_name`, `email`, `course`, `fee_paid` | `201 Created`, `409 Conflict`, `422` |
| `PUT` | `/enrollments/{enrollment_id}` | Full replacement of all editable fields (preserves ID) | `student_name`, `email`, `course`, `fee_paid`, `status` (all required) | `200 OK`, `400`, `404`, `409`, `422` |
| `PATCH` | `/enrollments/{enrollment_id}` | Partial update of provided fields only | Any subset of `student_name`, `email`, `course`, `fee_paid`, `status` | `200 OK`, `400`, `404`, `409`, `422` |
| `DELETE` | `/enrollments/{enrollment_id}` | Permanently remove enrollment row (preserves CSV header) | — | `204 No Content`, `404 Not Found` |

---

## Business Rules Reference

- **Courses & Max Fees:** `Python` (`12000`), `Playwright` (`15000`), `FastAPI` (`10000`)
- **Statuses:** `Active`, `Completed`, `Cancelled`
- **Email:** Valid format, normalized to lowercase, unique (case-insensitive) across all rows (`409 Conflict` on duplicate).
- **Fee Validation:** `fee_paid` must be a non-negative integer `<=` selected course fee (validated against the **new** course on `PATCH` course switches).
- **Initial Status:** New enrollments created via `POST` always start with `status = "Active"`.
- **Completion Rule:** `status = "Completed"` is allowed only when `fee_paid` equals the full course fee.
- **Cancellation Rule:** A `Cancelled` enrollment cannot transition back to `Active` or `Completed` (`400 Bad Request`).


