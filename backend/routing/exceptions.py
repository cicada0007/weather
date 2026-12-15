class APIValidationError(ValueError):
    """A client supplied an invalid request."""


class UpstreamServiceError(RuntimeError):
    """An upstream service failed or returned unusable data."""
