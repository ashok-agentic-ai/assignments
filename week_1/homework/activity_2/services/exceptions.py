class BusinessRuleError(Exception):
    """Raised when an inventory operation violates a domain business rule (400)."""


class ConflictRuleError(Exception):
    """Raised when an inventory operation conflicts with current stock state (409)."""
