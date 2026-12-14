class ExpenseServiceError(Exception):
    """Base domain exception for expense service operations."""


class RecordNotFoundError(ExpenseServiceError):
    """Raised when an expense ID does not exist (404)."""


class DuplicateRecordError(ExpenseServiceError):
    """Raised when creating an expense with an existing ID (400)."""
