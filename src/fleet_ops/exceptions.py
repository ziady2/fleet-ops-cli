"""Custom exception classes for fleet operations."""


class FleetOpsError(Exception):
    """Base exception for all fleet operations errors."""


class ValidationError(FleetOpsError):
    """Raised when input data fails validation."""


class NotFoundError(FleetOpsError):
    """Raised when a requested resource is not found."""


class DuplicateError(FleetOpsError):
    """Raised when attempting to create a duplicate resource."""


class StorageError(FleetOpsError):
    """Raised when a storage operation fails."""


class ConfigurationError(FleetOpsError):
    """Raised when configuration is invalid or missing."""


class AuthenticationError(FleetOpsError):
    """Raised when authentication fails."""


class AuthorizationError(FleetOpsError):
    """Raised when a user lacks permission for an operation."""


class RateLimitError(FleetOpsError):
    """Raised when rate limit is exceeded."""


class ExportError(FleetOpsError):
    """Raised when data export fails."""


class ImportError_(FleetOpsError):
    """Raised when data import fails."""


class SchedulingConflictError(FleetOpsError):
    """Raised when a scheduling conflict is detected."""

