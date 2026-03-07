"""Tags resource: happy path + error paths."""

from __future__ import annotations

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.exceptions import NotFoundError
from n8n.models.tags import Tag

BASE = "https://n8n.test"
KEY = "test-key"


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


TAG_DATA = {
    "id": "t1",
    "name": "production",
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z",
}
LIST_DATA = {"data": [TAG_DATA], "nextCursor": None}


class TestTagsList:
    async def test_list_returns_paginated(
        self, client: AsyncN8nClient, httpx_mock: HTTPXMock
    ):
        httpx_mock.add_response(url=f"{BASE}/api/v1/tags", json=LIST_DATA)
        page = await client.tags.list()
        assert len(page.data) == 1
        assert page.data[0].name == "production"
        assert page.next_cursor is None

    async def test_list_with_limit(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/tags?limit=5", json=LIST_DATA)
        page = await client.tags.list(limit=5)
        assert page.data


class TestTagsGet:
    async def test_get_tag(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/tags/t1", json=TAG_DATA)
        tag = await client.tags.get("t1")
        assert tag.id == "t1"
        assert tag.name == "production"

    async def test_get_not_found(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags/missing",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.tags.get("missing")


class TestTagsCreate:
    async def test_create_tag(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags", method="POST", status_code=201, json=TAG_DATA
        )
        tag = await client.tags.create(Tag(name="production"))
        assert tag.id == "t1"
        req = httpx_mock.get_request()
        import json

        body = json.loads(req.content)
        assert body["name"] == "production"


class TestTagsUpdate:
    async def test_update_tag(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        updated = {**TAG_DATA, "name": "staging"}
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags/t1", method="PUT", json=updated
        )
        tag = await client.tags.update("t1", Tag(name="staging"))
        assert tag.name == "staging"

    async def test_update_not_found(
        self, client: AsyncN8nClient, httpx_mock: HTTPXMock
    ):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags/missing",
            method="PUT",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.tags.update("missing", Tag(name="x"))


class TestTagsDelete:
    async def test_delete_tag(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags/t1", method="DELETE", json=TAG_DATA
        )
        tag = await client.tags.delete("t1")
        assert tag.id == "t1"

    async def test_delete_not_found(
        self, client: AsyncN8nClient, httpx_mock: HTTPXMock
    ):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/tags/missing",
            method="DELETE",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.tags.delete("missing")


class TestTagsListAll:
    async def test_list_all_multi_page(
        self, client: AsyncN8nClient, httpx_mock: HTTPXMock
    ):
        page1 = {"data": [{"id": "t1", "name": "tag1"}], "nextCursor": "p2"}
        page2 = {"data": [{"id": "t2", "name": "tag2"}], "nextCursor": None}
        httpx_mock.add_response(url=f"{BASE}/api/v1/tags", json=page1)
        httpx_mock.add_response(url=f"{BASE}/api/v1/tags?cursor=p2", json=page2)

        results = await client.tags.list_all().collect()
        assert len(results) == 2
        assert results[0].name == "tag1"
        assert results[1].name == "tag2"
