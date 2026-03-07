"""Test AsyncPaginator and Paginator cursor-following behavior."""

from __future__ import annotations

import pytest

from n8n._pagination import AsyncPaginator, Paginator
from n8n.models._base import PaginatedList
from n8n.models.tags import Tag


async def make_pages(pages: list[list[dict]]) -> None:
    """Helper: returns a fetch_page coroutine that serves successive pages."""
    call_count = 0

    async def fetch_page(cursor=None, **_kwargs):
        nonlocal call_count
        idx = call_count
        call_count += 1
        data = [Tag.model_validate(t) for t in pages[idx]]
        next_cursor = str(idx + 1) if idx + 1 < len(pages) else None
        return PaginatedList[Tag](data=data, next_cursor=next_cursor)

    return fetch_page  # type: ignore[return-value]


@pytest.mark.asyncio
async def test_single_page_no_cursor():
    async def fetch_page(cursor=None, **_kwargs):
        return PaginatedList[Tag](
            data=[Tag(name="alpha"), Tag(name="beta")],
            next_cursor=None,
        )

    results = []
    async for item in AsyncPaginator(fetch_page):
        results.append(item)

    assert len(results) == 2
    assert results[0].name == "alpha"


@pytest.mark.asyncio
async def test_multi_page_cursor_followed():
    call_cursors: list[str | None] = []

    async def fetch_page(cursor=None, **_kwargs):
        call_cursors.append(cursor)
        if cursor is None:
            return PaginatedList[Tag](
                data=[Tag(name="p1-item")],
                next_cursor="page2",
            )
        if cursor == "page2":
            return PaginatedList[Tag](
                data=[Tag(name="p2-item")],
                next_cursor=None,
            )
        raise AssertionError(f"Unexpected cursor: {cursor}")

    results = await AsyncPaginator(fetch_page).collect()

    assert len(results) == 2
    assert results[0].name == "p1-item"
    assert results[1].name == "p2-item"
    assert call_cursors == [None, "page2"]


@pytest.mark.asyncio
async def test_collect_returns_flat_list():
    async def fetch_page(cursor=None, **_kwargs):
        return PaginatedList[Tag](
            data=[Tag(name="x"), Tag(name="y"), Tag(name="z")],
            next_cursor=None,
        )

    items = await AsyncPaginator(fetch_page).collect()
    assert [t.name for t in items] == ["x", "y", "z"]


# ---------------------------------------------------------------------------
# Paginator (sync wrapper)
# ---------------------------------------------------------------------------


def _make_two_page_fetch():
    """Returns a fetch_page coroutine that serves two pages."""
    call_count = 0

    async def fetch_page(cursor=None, **_kwargs):
        nonlocal call_count
        if call_count == 0:
            call_count += 1
            return PaginatedList[Tag](data=[Tag(name="p1")], next_cursor="c2")
        return PaginatedList[Tag](data=[Tag(name="p2")], next_cursor=None)

    return fetch_page


def test_paginator_iter():
    """Paginator.__iter__ drains all pages synchronously."""
    import asyncio

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        items = list(Paginator(_make_two_page_fetch()))
        assert [t.name for t in items] == ["p1", "p2"]
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def test_paginator_collect():
    """Paginator.collect() returns the same flat list as iteration."""
    import asyncio

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        items = Paginator(_make_two_page_fetch()).collect()
        assert [t.name for t in items] == ["p1", "p2"]
    finally:
        loop.close()
        asyncio.set_event_loop(None)
