"""Users resource tests."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.models.users import UserCreate

BASE = "https://n8n.test"
KEY = "test-key"

USER_DATA = {
    "id": "u1",
    "email": "alice@example.com",
    "firstName": "Alice",
    "lastName": "Smith",
    "isPending": False,
    "role": "global:member",
}
LIST_DATA = {"data": [USER_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


async def test_list(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/users", json=LIST_DATA)
    page = await client.users.list()
    assert page.data[0].email == "alice@example.com"


async def test_create(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/users", method="POST", json=[USER_DATA])
    users = await client.users.create([UserCreate(email="alice@example.com")])
    assert users[0].email == "alice@example.com"


async def test_get(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/users/u1", json=USER_DATA)
    user = await client.users.get("u1")
    assert user.id == "u1"


async def test_delete(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/users/u1", method="DELETE", status_code=200
    )
    await client.users.delete("u1")


async def test_change_role(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/users/u1/role", method="PATCH", status_code=200
    )
    await client.users.change_role("u1", "global:admin")
    req = httpx_mock.get_request()
    body = json.loads(req.content)
    assert body["newRoleName"] == "global:admin"


async def test_list_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [USER_DATA], "nextCursor": "p2"}
    p2 = {
        "data": [{**USER_DATA, "id": "u2", "email": "bob@example.com"}],
        "nextCursor": None,
    }
    httpx_mock.add_response(url=f"{BASE}/api/v1/users", json=p1)
    httpx_mock.add_response(url=f"{BASE}/api/v1/users?cursor=p2", json=p2)
    results = await client.users.list_all().collect()
    assert len(results) == 2
