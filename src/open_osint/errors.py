class OpenOsintError(Exception):
    """Base class for expected application errors."""


class ValidationError(OpenOsintError):
    """Input failed validation."""


class NotFoundError(OpenOsintError):
    """Requested case or record does not exist."""


class IntegrityError(OpenOsintError):
    """Stored evidence failed an integrity check."""
