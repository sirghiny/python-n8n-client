from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from n8n._http import HttpClient
from n8n._pagination import AsyncPaginator
from n8n.models._base import N8nModel, PaginatedList

T = TypeVar("T", bound=N8nModel)


class BaseResource:
    """Base class for all resource groups."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def _list_all(
        self,
        fetch_page: Callable[..., Coroutine[Any, Any, PaginatedList[T]]],
        **params: object,
    ) -> AsyncPaginator[T]:
        return AsyncPaginator(fetch_page, **params)
