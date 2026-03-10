from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Coroutine, Iterator
from typing import Any, Generic, TypeVar

from n8n.models._base import N8nModel, PaginatedList

T = TypeVar("T", bound=N8nModel)


class AsyncPaginator(Generic[T]):
    """Async iterator that transparently follows nextCursor."""

    def __init__(
        self,
        fetch_page: Callable[..., Coroutine[Any, Any, PaginatedList[T]]],
        **params: object,
    ) -> None:
        self._fetch_page = fetch_page
        self._params = params

    def __aiter__(self) -> AsyncIterator[T]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[T]:
        cursor: str | None = None
        while True:
            page: PaginatedList[T] = await self._fetch_page(
                cursor=cursor, **self._params
            )
            for item in page.data:
                yield item
            cursor = page.next_cursor
            if cursor is None:
                break

    async def collect(self) -> list[T]:
        """Drain all pages into a list."""
        return [item async for item in self]


class Paginator(Generic[T]):
    """Sync wrapper around AsyncPaginator for use with N8nClient."""

    def __init__(
        self,
        fetch_page: Callable[..., Coroutine[Any, Any, PaginatedList[T]]],
        *,
        loop: asyncio.AbstractEventLoop | None = None,
        **params: object,
    ) -> None:
        self._async_paginator: AsyncPaginator[T] = AsyncPaginator(fetch_page, **params)
        self._loop = loop or asyncio.new_event_loop()

    def __iter__(self) -> Iterator[T]:
        async def collect_all() -> list[T]:
            return await self._async_paginator.collect()

        items = self._loop.run_until_complete(collect_all())
        return iter(items)

    def collect(self) -> list[T]:
        """Drain all pages into a list."""
        return list(self)
