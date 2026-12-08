from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path
from typing import Any, Callable

from .exceptions import RecordNotFoundError, ValidationError
from .id_generator import DurableCounterGenerator, IDGenerator


def parse_bool(value: str | bool) -> bool:
    """Safely convert CSV string booleans to Python bool."""
    if isinstance(value, bool):
        return value
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


class CSVRepository:
    """
    Reusable CRUD repository backed by a CSV file.

    Limitation:
        CSV storage does not support concurrent writes across multiple API
        requests or worker processes (risk of lost updates). In production,
        use file locking for single-node apps or migrate this repository
        interface to an ACID database (e.g., PostgreSQL or SQLite WAL).
    """

    def __init__(
        self,
        file_path: str | Path,
        fieldnames: list[str],
        schema: dict[str, Callable[[Any], Any]],
        id_field: str = "id",
        id_generator: IDGenerator | None = None,
        validator: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        if id_field not in fieldnames:
            raise ValueError(f"id_field {id_field!r} must be in fieldnames.")

        self.file_path = Path(file_path)
        self.fieldnames = list(fieldnames)
        self.schema = schema
        self.id_field = id_field
        self.validator = validator

        # Requirement 1: Create CSV with headers on startup if missing
        self._ensure_file_exists()

        # Requirement 8: Default to durable numeric counter seeded from existing IDs
        if id_generator is None:
            existing_ids = [
                int(row[self.id_field]) for row in self.get_all()
            ]
            self.id_generator: IDGenerator = DurableCounterGenerator(
                self.file_path, existing_ids
            )
        else:
            self.id_generator = id_generator

    def _ensure_file_exists(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self._atomic_write([])

    def _deserialize_row(self, raw_row: dict[str, str]) -> dict[str, Any]:
        """Requirement 2: Convert CSV string values to typed Python objects."""
        typed_row: dict[str, Any] = {}
        for field in self.fieldnames:
            raw_val = raw_row.get(field, "")
            converter = self.schema.get(field)
            typed_row[field] = converter(raw_val) if converter else raw_val
        return typed_row

    def _serialize_row(self, record: dict[str, Any]) -> dict[str, Any]:
        """Ensure only declared fieldnames are written."""
        return {field: record.get(field, "") for field in self.fieldnames}

    def _validate(self, record: dict[str, Any]) -> None:
        """Requirement 7: Block writes when validation fails."""
        if self.validator is not None:
            self.validator(record)

    def _atomic_write(self, records: list[dict[str, Any]]) -> None:
        """
        Requirements 3, 4, 6, 10:
        Write to a temporary file in the same directory using exact header
        order, always write the header (even if records is empty), and
        atomically replace the original file.
        """
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=self.file_path.parent,
                delete=False,
                newline="",
                encoding="utf-8",
            ) as tmp:
                tmp_path = tmp.name
                writer = csv.DictWriter(tmp, fieldnames=self.fieldnames)
                writer.writeheader()
                for record in records:
                    writer.writerow(self._serialize_row(record))
                tmp.flush()
                os.fsync(tmp.fileno())

            # Replace only after file is flushed and closed (Windows-safe)
            os.replace(tmp_path, self.file_path)
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def get_all(self) -> list[dict[str, Any]]:
        """Requirement 2: Read with csv.DictReader and cast types."""
        with self.file_path.open(mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return [self._deserialize_row(row) for row in reader]

    def get_by_id(self, record_id: Any) -> dict[str, Any] | None:
        for row in self.get_all():
            if row[self.id_field] == record_id:
                return row
        return None

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate, assign a unique ID, and atomically persist the new row."""
        # Pre-validate payload structure before consuming a durable ID
        candidate = {field: payload.get(field) for field in self.fieldnames}
        candidate[self.id_field] = 0  # Temporary placeholder for validation
        self._validate(candidate)

        new_record = dict(candidate)
        new_record[self.id_field] = self.id_generator.next_id()

        records = self.get_all()
        records.append(new_record)
        self._atomic_write(records)
        return new_record

    def update(self, record_id: Any, updates: dict[str, Any]) -> dict[str, Any]:
        """Requirement 5: Validate and rewrite CSV so disk matches API response."""
        records = self.get_all()
        updated_record: dict[str, Any] | None = None

        for idx, row in enumerate(records):
            if row[self.id_field] == record_id:
                candidate = {**row, **updates, self.id_field: record_id}
                self._validate(candidate)
                records[idx] = candidate
                updated_record = candidate
                break

        if updated_record is None:
            raise RecordNotFoundError(f"Record with {self.id_field}={record_id!r} not found.")

        self._atomic_write(records)
        return updated_record

    def delete(self, record_id: Any) -> dict[str, Any]:
        """Requirements 5 & 10: Remove row, rewrite CSV, preserve headers if empty."""
        records = self.get_all()
        remaining: list[dict[str, Any]] = []
        deleted_record: dict[str, Any] | None = None

        for row in records:
            if row[self.id_field] == record_id:
                deleted_record = row
            else:
                remaining.append(row)

        if deleted_record is None:
            raise RecordNotFoundError(f"Record with {self.id_field}={record_id!r} not found.")

        self._atomic_write(remaining)
        return deleted_record