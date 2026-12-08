class StorageError(Exception):
    """Base exception for CSV storage operations."""


class ValidationError(StorageError):
    """Raised when a record fails domain validation before saving."""


class RecordNotFoundError(StorageError):
    """Raised when an update or delete targets a non-existent ID."""