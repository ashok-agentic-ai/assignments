from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path
from typing import Any, Generic, Iterable, TypeVar

from pydantic import BaseModel

from .exceptions import DuplicateRecordError, RecordNotFoundError
from .id_generator import DurableCounterGenerator, IDGenerator

T = TypeVar("T", bound=BaseModel)


class CSVRepository(Generic[T]):
    """
    Reusable, type-safe CRUD repository backed by a CSV file and Pydantic v2.

    Concurrency & Production Caveat:
        CSV file storage lacks row-level locking and ACID transactions. Even though
        each individual file swap is atomic via ``os.replace()``, concurrent API
        writes follow a read-modify-write cycle and can suffer from lost updates
        (two writers reading the same snapshot, with the second overwrite silently
        discarding the first writer's changes).

        Production mitigations:
        - Single-node deployments: Wrap read-modify-write operations and counter
          updates with advisory OS file locking (e.g., ``portalocker`` or
          ``fcntl.flock`` / ``msvcrt.locking``).
        - Multi-instance production: Swap this implementation behind the same
          repository interface for a transactional database such as PostgreSQL
          or SQLite in WAL mode.
    """

    def __init__(
        self,
        file_path: str | Path,
        model: type[T],
        id_field: str = "id",
        unique_fields: Iterable[str] = (),
        id_generator: IDGenerator | None = None,
    ) -> None:
        self.file_path = Path(file_path)
        self.model = model
        self.fieldnames = list(model.model_fields.keys())
        self.id_field = id_field
        self.unique_fields = list(unique_fields)

        if id_field not in self.fieldnames:
            raise ValueError(
                f"id_field {id_field!r} not found in {model.__name__} fields."
            )
        for field in self.unique_fields:
            if field not in self.fieldnames:
                raise ValueError(
                    f"unique_field {field!r} not found in {model.__name__} fields."
                )

        self._ensure_file_exists()

        if id_generator is None:
            existing_ids = [
                int(getattr(record, self.id_field)) for record in self.get_all()
            ]
            self.id_generator: IDGenerator = DurableCounterGenerator(
                self.file_path, existing_ids
            )
        else:
            self.id_generator = id_generator

    def _ensure_file_exists(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists() or self.file_path.stat().st_size == 0:
            self._atomic_write([])

    def _check_unique_constraints(
        self,
        candidate: T,
        existing_records: list[T],
        exclude_id: Any = None,
    ) -> None:
        """Req 7: Reject duplicate unique fields before mutating IDs or disk."""
        for field in self.unique_fields:
            candidate_val = getattr(candidate, field)
            norm_candidate = (
                candidate_val.lower() if isinstance(candidate_val, str) else candidate_val
            )
            for row in existing_records:
                if exclude_id is not None and getattr(row, self.id_field) == exclude_id:
                    continue
                row_val = getattr(row, field)
                norm_row = row_val.lower() if isinstance(row_val, str) else row_val
                if norm_candidate == norm_row:
                    raise DuplicateRecordError(
                        f"Duplicate value for unique field {field!r}: {candidate_val!r}"
                    )

    def _atomic_write(self, records: list[T]) -> None:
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
                    writer.writerow(record.model_dump(mode="json"))
                tmp.flush()
                os.fsync(tmp.fileno())

            os.replace(tmp_path, self.file_path)
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def get_all(self) -> list[T]:
        with self.file_path.open(mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return [self.model.model_validate(row) for row in reader]

    def get_by_id(self, record_id: Any) -> T | None:
        for record in self.get_all():
            if getattr(record, self.id_field) == record_id:
                return record
        return None

    def create(self, payload: dict[str, Any]) -> T:
        data = {k: v for k, v in payload.items() if k != self.id_field}

        # Validate schema and uniqueness BEFORE incrementing the durable counter
        preview_id = self.id_generator.peek_next_id()
        validated = self.model.model_validate({**data, self.id_field: preview_id})

        records = self.get_all()
        self._check_unique_constraints(validated, records)

        committed_id = self.id_generator.next_id()
        new_record = validated.model_copy(update={self.id_field: committed_id})

        records.append(new_record)
        self._atomic_write(records)
        return new_record

    def update(self, record_id: Any, updates: dict[str, Any]) -> T:
        records = self.get_all()
        updated_record: T | None = None

        for idx, record in enumerate(records):
            if getattr(record, self.id_field) == record_id:
                merged = {
                    **record.model_dump(),
                    **updates,
                    self.id_field: record_id,
                }
                candidate = self.model.model_validate(merged)
                self._check_unique_constraints(
                    candidate, records, exclude_id=record_id
                )
                records[idx] = candidate
                updated_record = candidate
                break

        if updated_record is None:
            raise RecordNotFoundError(
                f"{self.model.__name__} with {self.id_field}={record_id!r} not found."
            )

        self._atomic_write(records)
        return updated_record

    def delete(self, record_id: Any) -> T:
        records = self.get_all()
        remaining: list[T] = []
        deleted_record: T | None = None

        for record in records:
            if getattr(record, self.id_field) == record_id:
                deleted_record = record
            else:
                remaining.append(record)

        if deleted_record is None:
            raise RecordNotFoundError(
                f"{self.model.__name__} with {self.id_field}={record_id!r} not found."
            )

        self._atomic_write(remaining)
        return deleted_record