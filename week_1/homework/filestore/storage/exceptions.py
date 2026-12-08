class StorageError(Exception):
    """Base exception for CSV storage operations."""


class RecordNotFoundError(StorageError):
    """Raised when an update or delete targets a non-existent ID."""


class DuplicateRecordError(StorageError):
    """Raised when a create or update violates a unique field constraint."""