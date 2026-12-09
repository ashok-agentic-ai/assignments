class BusinessRuleError(Exception):
    """Raised when an enrollment operation violates a domain business rule (400)."""


class MissingFieldError(Exception):
    """Raised when required fields for POST or PUT are omitted (422)."""
