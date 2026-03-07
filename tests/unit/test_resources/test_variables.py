"""Variables resource tests."""

from __future__ import annotations

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.exceptions import NotFoundError
from n8n.models.variables import VariableCreate

BASE = "https://n8n.test"
KEY = "test-key"

VAR_DATA = {"id": "v1", "key": "SMTP_HOST", "value": "mail.example.com", "type": None}
LIST_DATA = {"data": [VAR_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


async def test_list(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/variables", json=LIST_DATA)
    page = await client.variables.list()
    assert page.data[0].key == "SMTP_HOST"


async def test_create(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/variables", method="POST", status_code=201
    )
    await client.variables.create(
        VariableCreate(key="SMTP_HOST", value="mail.example.com")
    )


async def test_update(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/variables/v1", method="PUT", status_code=204
    )
    await client.variables.update(
        "v1", VariableCreate(key="SMTP_HOST", value="new.host")
    )


async def test_delete(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/variables/v1", method="DELETE", status_code=204
    )
    await client.variables.delete("v1")


async def test_list_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [VAR_DATA], "nextCursor": "p2"}
    p2 = {"data": [{**VAR_DATA, "id": "v2", "key": "DB_URL"}], "nextCursor": None}
    httpx_mock.add_response(url=f"{BASE}/api/v1/variables", json=p1)
    httpx_mock.add_response(url=f"{BASE}/api/v1/variables?cursor=p2", json=p2)
    results = await client.variables.list_all().collect()
    assert len(results) == 2


async def test_delete_not_found(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/variables/missing",
        method="DELETE",
        status_code=404,
        json={"message": "Not found"},
    )
    with pytest.raises(NotFoundError):
        await client.variables.delete("missing")
