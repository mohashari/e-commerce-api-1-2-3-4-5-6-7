"""Domain-specific exceptions mapped to HTTP status codes in the API layer."""

from __future__ import annotations


class AppError(Exception):
    """Base application exception carrying an HTTP status code and detail message."""

    status_code: int = 400

    def __init__(self, detail: str, status_code: int | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code


class BadRequestError(AppError):
    """Raised when input violates business rules."""

    status_code = 400


class UnauthorizedError(AppError):
    """Raised when authentication fails or credentials are missing."""

    status_code = 401


class ForbiddenError(AppError):
    """Raised when an authenticated user lacks required permissions."""

    status_code = 403


class NotFoundError(AppError):
    """Raised when a requested entity does not exist."""

    status_code = 404


class ConflictError(AppError):
    """Raised when a resource conflicts with existing state (e.g., duplicate slug/email)."""

    status_code = 409
