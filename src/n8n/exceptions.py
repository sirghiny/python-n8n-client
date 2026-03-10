from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx


class N8nError(Exception):
    """Base exception for all n8n SDK errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response: "httpx.Response | None" = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response = response

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status_code={self.status_code}, message={self.message!r})"


class AuthenticationError(N8nError):
    """401 — Invalid or missing API key."""


class ForbiddenError(N8nError):
    """403 — Insufficient permissions."""


class NotFoundError(N8nError):
    """404 — Resource not found."""


class BadRequestError(N8nError):
    """400 — Invalid request data."""


class ConflictError(N8nError):
    """409 — Conflict (e.g. duplicate name)."""


class ServerError(N8nError):
    """500 — Internal server error."""


class ConnectionError(N8nError):
    """Network-level failure (wraps httpx transport errors)."""

    def __init__(self, message: str, cause: BaseException | None = None) -> None:
        super().__init__(message, status_code=None, response=None)
        self.__cause__ = cause


_STATUS_MAP: dict[int, type[N8nError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    403: ForbiddenError,
    404: NotFoundError,
    409: ConflictError,
    500: ServerError,
}


def raise_for_status(response: "httpx.Response") -> None:
    """Raise the appropriate N8nError subclass for non-2xx responses."""
    if response.is_success:
        return
    code = response.status_code
    exc_class: type[N8nError]
    if code >= 500:
        exc_class = ServerError
    else:
        exc_class = _STATUS_MAP.get(code, N8nError)
    try:
        body = response.json()
        message = body.get("message") or body.get("error") or response.text
    except Exception:
        message = response.text or f"HTTP {code}"
    raise exc_class(message=message, status_code=code, response=response)
