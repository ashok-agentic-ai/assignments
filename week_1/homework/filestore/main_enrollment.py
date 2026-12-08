from pathlib import Path
from pydantic import ValidationError

from schemas.enrollment import Enrollment
from storage.csv_repository import CSVRepository
from storage.exceptions import DuplicateRecordError

CSV_PATH = Path("data/enrollments.csv")

# Start from an empty file store (CSVRepository auto-creates CSV with header)
repo = CSVRepository(
    file_path=CSV_PATH,
    model=Enrollment,
    id_field="enrollment_id",
    unique_fields=["email"],
)

assert repo.get_all() == []

# 1. Create initial enrollment from an empty store (ID starts at 1)
arun = repo.create({
    "student_name": "Arun",
    "email": "arun@example.com",
    "course": "Python",
    "fee_paid": 12000,
    "status": "Active",
})
assert arun.enrollment_id == 1

rows = repo.get_all()
assert len(rows) == 1
assert rows[0].enrollment_id == 1 and isinstance(rows[0].fee_paid, float)

# 2. Block duplicate email (case-insensitive) -> counter must NOT advance
try:
    repo.create({
        "student_name": "Arun Duplicate",
        "email": "ARUN@example.com",
        "course": "Python",
        "fee_paid": 6000,
        "status": "Active",
    })
except DuplicateRecordError as exc:
    print("Blocked duplicate email:", exc)

# 3. Block fee exceeding course total -> counter must NOT advance
try:
    repo.create({
        "student_name": "Kiran",
        "email": "kiran@example.com",
        "course": "FastAPI",
        "fee_paid": 12000,  # FastAPI max is 10000
        "status": "Active",
    })
except ValidationError as exc:
    print("Blocked overpayment:", exc.errors()[0]["msg"])

# 4. Valid create -> gets ID 2 (previous failed creates did not waste IDs)
created = repo.create({
    "student_name": "Divya",
    "email": "divya@example.com",
    "course": "FastAPI",
    "fee_paid": 5000,
    "status": "Active",
})
assert created.enrollment_id == 2
assert created.balance_due == 5000.0

# 5. Update own record without self-collision on email
updated = repo.update(created.enrollment_id, {"fee_paid": 10000, "status": "Completed"})
assert updated.status == "Completed"
assert updated.balance_due == 0.0
print("Enrollment CRUD verification passed.")
