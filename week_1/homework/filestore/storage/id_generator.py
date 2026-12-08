from __future__ import annotations

import os
import tempfile
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable


class IDGenerator(ABC):
    @abstractmethod
    def peek_next_id(self) -> int | str:
        """Preview a valid ID for pre-save validation without mutating state."""

    @abstractmethod
    def next_id(self) -> int | str:
        """Issue and persist a guaranteed-unique ID."""


class UUIDGenerator(IDGenerator):
    def peek_next_id(self) -> str:
        return str(uuid.uuid4())

    def next_id(self) -> str:
        return str(uuid.uuid4())


class DurableCounterGenerator(IDGenerator):
    """
    Persists the highest issued numeric ID in a sidecar file so IDs
    never collide after row deletions or application restarts.
    """

    def __init__(self, csv_path: Path, existing_ids: Iterable[int] = ()) -> None:
        self.counter_path = csv_path.parent / f".{csv_path.stem}.counter"
        self._initialize(existing_ids)

    def _initialize(self, existing_ids: Iterable[int]) -> None:
        max_existing = max(existing_ids, default=0)
        if not self.counter_path.exists() or self.counter_path.stat().st_size == 0:
            self._write_counter(max_existing)
        elif max_existing > self._read_counter():
            self._write_counter(max_existing)

    def _read_counter(self) -> int:
        return int(self.counter_path.read_text(encoding="utf-8").strip())

    def _write_counter(self, value: int) -> None:
        self.counter_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=self.counter_path.parent,
                delete=False,
                encoding="utf-8",
            ) as tmp:
                tmp_path = tmp.name
                tmp.write(str(value))
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, self.counter_path)
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def peek_next_id(self) -> int:
        return self._read_counter() + 1

    def next_id(self) -> int:
        new_id = self._read_counter() + 1
        self._write_counter(new_id)
        return new_id