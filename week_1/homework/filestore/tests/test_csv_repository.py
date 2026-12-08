from __future__ import annotations

import csv
import os
import sys
import uuid
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError

FILESTORE_ROOT = Path(__file__).resolve().parents[1]
if str(FILESTORE_ROOT) not in sys.path:
    sys.path.insert(0, str(FILESTORE_ROOT))

from schemas.enrollment import COURSE_FEES, Enrollment
from schemas.inventory import InventoryItem
from storage import (
    CSVRepository,
    DuplicateRecordError,
    RecordNotFoundError,
    UUIDGenerator,
)

INVENTORY_HEADER = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]

ENROLLMENT_HEADER = [
    "enrollment_id",
    "student_name",
    "email",
    "course",
    "fee_paid",
    "status",
]


def _read_raw_rows(csv_path: Path) -> list[list[str]]:
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


# ---------------------------------------------------------------------------
# Req 1, 2, 3, 4: Empty Store Startup, Typed Reads, Exact Headers, No Dup Headers
# ---------------------------------------------------------------------------


def test_startup_initializes_missing_csv_and_zero_counter(tmp_path: Path) -> None:
    inv_path = tmp_path / "data" / "inventory.csv"
    enr_path = tmp_path / "data" / "enrollments.csv"

    assert not inv_path.exists()
    assert not enr_path.exists()

    inv_repo = CSVRepository(inv_path, InventoryItem, id_field="product_id")
    enr_repo = CSVRepository(
        enr_path, Enrollment, id_field="enrollment_id", unique_fields=["email"]
    )

    assert inv_path.exists()
    assert enr_path.exists()
    assert _read_raw_rows(inv_path) == [INVENTORY_HEADER]
    assert _read_raw_rows(enr_path) == [ENROLLMENT_HEADER]
    assert inv_repo.get_all() == []
    assert enr_repo.get_all() == []
    assert (inv_path.parent / ".inventory.counter").read_text(encoding="utf-8").strip() == "0"
    assert (enr_path.parent / ".enrollments.counter").read_text(encoding="utf-8").strip() == "0"


def test_empty_zero_byte_csv_is_initialized_with_header(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    csv_path.write_text("", encoding="utf-8")

    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")
    assert _read_raw_rows(csv_path) == [INVENTORY_HEADER]
    assert repo.get_all() == []


def test_typed_reads_and_exact_header_order_inventory(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    repo.create(
        {
            "product_name": "Keyboard",
            "category": "Accessories",
            "unit_price": 800,
            "quantity": 15,
            "reorder_level": 5,
        }
    )
    repo.create(
        {
            "product_name": "Mouse",
            "category": "Accessories",
            "unit_price": 450,
            "quantity": 4,
            "reorder_level": 5,
        }
    )

    items = repo.get_all()
    assert len(items) == 2
    first = items[0]
    assert isinstance(first, InventoryItem)
    assert first.product_id == 1 and type(first.product_id) is int
    assert first.product_name == "Keyboard" and type(first.product_name) is str
    assert first.unit_price == 800.0 and type(first.unit_price) is float
    assert first.quantity == 15 and type(first.quantity) is int
    assert first.reorder_level == 5 and type(first.reorder_level) is int

    fetched = repo.get_by_id(2)
    assert fetched is not None and fetched.product_name == "Mouse"
    assert repo.get_by_id(999) is None

    raw_rows = _read_raw_rows(csv_path)
    assert raw_rows[0] == INVENTORY_HEADER
    assert sum(1 for row in raw_rows if row == INVENTORY_HEADER) == 1
    assert len(raw_rows) == 3  # 1 header + 2 records


def test_typed_reads_and_balance_due_not_in_csv_enrollment(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    repo = CSVRepository(
        csv_path, Enrollment, id_field="enrollment_id", unique_fields=["email"]
    )

    created = repo.create(
        {
            "student_name": "  Divya  ",
            "email": "  DIVYA@Example.COM ",
            "course": "FastAPI",
            "fee_paid": 4000,
            "status": "Active",
        }
    )

    assert created.enrollment_id == 1
    assert created.student_name == "Divya"
    assert created.email == "divya@example.com"
    assert created.fee_paid == 4000.0 and type(created.fee_paid) is float
    assert created.balance_due == COURSE_FEES["FastAPI"] - 4000.0 == 6000.0

    raw_rows = _read_raw_rows(csv_path)
    assert raw_rows[0] == ENROLLMENT_HEADER
    assert "balance_due" not in raw_rows[0]
    assert sum(1 for row in raw_rows if row == ENROLLMENT_HEADER) == 1
    assert len(raw_rows) == 2  # 1 header + 1 record


# ---------------------------------------------------------------------------
# Req 5 & 6: Consistent Rewrites & Atomic Writes (Temp File Cleanup)
# ---------------------------------------------------------------------------


def test_consistent_rewrites_on_create_update_delete(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    first = repo.create(
        {
            "product_name": "Keyboard",
            "category": "Accessories",
            "unit_price": 800,
            "quantity": 15,
            "reorder_level": 5,
        }
    )
    second = repo.create(
        {
            "product_name": "USB-C Hub",
            "category": "Accessories",
            "unit_price": 1200,
            "quantity": 10,
            "reorder_level": 3,
        }
    )
    assert (first.product_id, second.product_id) == (1, 2)
    assert len(_read_raw_rows(csv_path)) == 3

    updated = repo.update(1, {"quantity": 20, "unit_price": 899.5})
    assert updated.quantity == 20
    assert updated.unit_price == 899.5
    assert repo.get_by_id(1) == updated

    deleted = repo.delete(2)
    assert deleted.product_id == 2
    assert repo.get_by_id(2) is None
    assert len(_read_raw_rows(csv_path)) == 2

    # No stray temp files left in directory
    files_in_dir = {p.name for p in tmp_path.iterdir()}
    assert files_in_dir == {"inventory.csv", ".inventory.counter"}


def test_atomic_write_cleans_up_temp_file_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")
    repo.create(
        {
            "product_name": "Keyboard",
            "category": "Accessories",
            "unit_price": 800,
            "quantity": 15,
            "reorder_level": 5,
        }
    )
    original_content = csv_path.read_text(encoding="utf-8")

    def boom(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        raise OSError("Simulated disk replace failure")

    monkeypatch.setattr(os, "replace", boom)

    with pytest.raises(OSError, match="Simulated disk replace failure"):
        repo.update(1, {"quantity": 99})

    # Original file must remain intact and no temp file should be left behind
    assert csv_path.read_text(encoding="utf-8") == original_content
    files_in_dir = {p.name for p in tmp_path.iterdir()}
    assert files_in_dir == {"inventory.csv", ".inventory.counter"}


# ---------------------------------------------------------------------------
# Req 7: Strict Validation Gate (No Disk Write, No Counter Burn)
# ---------------------------------------------------------------------------


def test_failed_inventory_validation_does_not_write_or_burn_id(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")
    counter_path = tmp_path / ".inventory.counter"
    before_csv = csv_path.read_text(encoding="utf-8")

    # Negative unit_price
    with pytest.raises(ValidationError):
        repo.create(
            {
                "product_name": "Broken",
                "category": "Accessories",
                "unit_price": -10,
                "quantity": 1,
                "reorder_level": 1,
            }
        )

    # Extra forbidden field
    with pytest.raises(ValidationError):
        repo.create(
            {
                "product_name": "Extra",
                "category": "Accessories",
                "unit_price": 100,
                "quantity": 1,
                "reorder_level": 1,
                "unexpected": "nope",
            }
        )

    assert csv_path.read_text(encoding="utf-8") == before_csv
    assert counter_path.read_text(encoding="utf-8").strip() == "0"

    # First valid create still gets ID 1
    valid = repo.create(
        {
            "product_name": "Webcam",
            "category": "Accessories",
            "unit_price": 2500,
            "quantity": 6,
            "reorder_level": 2,
        }
    )
    assert valid.product_id == 1


def test_failed_enrollment_validation_and_duplicate_do_not_burn_id(
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "enrollments.csv"
    repo = CSVRepository(
        csv_path, Enrollment, id_field="enrollment_id", unique_fields=["email"]
    )
    counter_path = tmp_path / ".enrollments.counter"

    first = repo.create(
        {
            "student_name": "Arun",
            "email": "arun@example.com",
            "course": "Python",
            "fee_paid": 12000,
            "status": "Active",
        }
    )
    assert first.enrollment_id == 1
    before_csv = csv_path.read_text(encoding="utf-8")

    # Overpayment for FastAPI (max 10000)
    with pytest.raises(ValidationError):
        repo.create(
            {
                "student_name": "Kiran",
                "email": "kiran@example.com",
                "course": "FastAPI",
                "fee_paid": 12000,
                "status": "Active",
            }
        )

    # Invalid email format
    with pytest.raises(ValidationError):
        repo.create(
            {
                "student_name": "Kiran",
                "email": "not-an-email",
                "course": "Python",
                "fee_paid": 5000,
                "status": "Active",
            }
        )

    # Invalid course
    with pytest.raises(ValidationError):
        repo.create(
            {
                "student_name": "Kiran",
                "email": "kiran@example.com",
                "course": "Rust",
                "fee_paid": 5000,
                "status": "Active",
            }
        )

    # Case-insensitive duplicate email
    with pytest.raises(DuplicateRecordError):
        repo.create(
            {
                "student_name": "Arun Clone",
                "email": "ARUN@EXAMPLE.COM",
                "course": "Python",
                "fee_paid": 6000,
                "status": "Active",
            }
        )

    assert csv_path.read_text(encoding="utf-8") == before_csv
    assert counter_path.read_text(encoding="utf-8").strip() == "1"

    # Next valid create still gets ID 2
    created = repo.create(
        {
            "student_name": "Divya",
            "email": "divya@example.com",
            "course": "Playwright",
            "fee_paid": 7500,
            "status": "Active",
        }
    )
    assert created.enrollment_id == 2
    assert created.balance_due == 7500.0


# ---------------------------------------------------------------------------
# Req 8: Collision-Free IDs (Deletion + Restart Persistence & UUIDGenerator)
# ---------------------------------------------------------------------------


def test_durable_counter_survives_deletions_and_restarts(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    created = repo.create(
        {
            "product_name": "USB-C Hub",
            "category": "Accessories",
            "unit_price": 1200,
            "quantity": 10,
            "reorder_level": 3,
        }
    )
    assert created.product_id == 1

    # Delete record 1 and simulate application restart
    repo.delete(1)
    restarted_repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    next_item = restarted_repo.create(
        {
            "product_name": "Webcam",
            "category": "Accessories",
            "unit_price": 2500,
            "quantity": 6,
            "reorder_level": 2,
        }
    )
    assert next_item.product_id == 2


def test_uuid_generator_pluggable_support(tmp_path: Path) -> None:
    class AuditEntry(BaseModel):
        model_config = ConfigDict(extra="forbid")
        entry_id: str = Field(min_length=1)
        message: str = Field(min_length=1)

    csv_path = tmp_path / "audit.csv"
    repo = CSVRepository(
        csv_path,
        AuditEntry,
        id_field="entry_id",
        id_generator=UUIDGenerator(),
    )

    first = repo.create({"message": "hello"})
    second = repo.create({"message": "world"})

    assert first.entry_id != second.entry_id
    assert uuid.UUID(first.entry_id).version == 4
    assert uuid.UUID(second.entry_id).version == 4


# ---------------------------------------------------------------------------
# Req 9: Concurrency Documentation
# ---------------------------------------------------------------------------


def test_concurrency_caveat_and_mitigations_documented() -> None:
    doc = CSVRepository.__doc__ or ""
    lowered = doc.lower()
    assert "locking" in lowered
    assert "acid" in lowered or "lost updates" in lowered
    assert "postgresql" in lowered or "sqlite" in lowered


# ---------------------------------------------------------------------------
# Req 10: Header Preservation When All Rows Deleted
# ---------------------------------------------------------------------------


def test_header_preserved_when_all_rows_deleted(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    for name in ("Keyboard", "Mouse", "Monitor"):
        repo.create(
            {
                "product_name": name,
                "category": "Hardware",
                "unit_price": 1000,
                "quantity": 5,
                "reorder_level": 2,
            }
        )

    for pid in (1, 2, 3):
        repo.delete(pid)

    assert repo.get_all() == []
    assert _read_raw_rows(csv_path) == [INVENTORY_HEADER]

    # Restarting after full wipe continues counter from 3 -> 4
    restarted = CSVRepository(csv_path, InventoryItem, id_field="product_id")
    item = restarted.create(
        {
            "product_name": "Dock",
            "category": "Accessories",
            "unit_price": 5000,
            "quantity": 2,
            "reorder_level": 1,
        }
    )
    assert item.product_id == 4


# ---------------------------------------------------------------------------
# Req 11: Generic Uniqueness on Update & Error Handling
# ---------------------------------------------------------------------------


def test_unique_field_update_allows_self_and_blocks_collision(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    repo = CSVRepository(
        csv_path, Enrollment, id_field="enrollment_id", unique_fields=["email"]
    )

    repo.create(
        {
            "student_name": "Arun",
            "email": "arun@example.com",
            "course": "Python",
            "fee_paid": 12000,
            "status": "Active",
        }
    )
    repo.create(
        {
            "student_name": "Meena",
            "email": "meena@example.com",
            "course": "Playwright",
            "fee_paid": 15000,
            "status": "Active",
        }
    )

    # Updating own record with same email (different case) must succeed
    updated = repo.update(
        1, {"email": "ARUN@example.com", "status": "Completed"}
    )
    assert updated.email == "arun@example.com"
    assert updated.status == "Completed"

    # Updating record 1 to collide with record 2's email must fail
    with pytest.raises(DuplicateRecordError):
        repo.update(1, {"email": "MEENA@example.com"})

    # Record 1 must remain unchanged after failed update
    assert repo.get_by_id(1).email == "arun@example.com"


def test_not_found_and_invalid_repo_config_errors(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    repo = CSVRepository(csv_path, InventoryItem, id_field="product_id")

    with pytest.raises(RecordNotFoundError):
        repo.update(999, {"quantity": 1})

    with pytest.raises(RecordNotFoundError):
        repo.delete(999)

    with pytest.raises(ValueError, match="id_field"):
        CSVRepository(tmp_path / "bad1.csv", InventoryItem, id_field="nonexistent")

    with pytest.raises(ValueError, match="unique_field"):
        CSVRepository(
            tmp_path / "bad2.csv",
            InventoryItem,
            id_field="product_id",
            unique_fields=["nonexistent"],
        )
