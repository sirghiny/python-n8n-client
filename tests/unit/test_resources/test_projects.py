"""Projects resource tests."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.models.projects import Project, ProjectUserRelation

BASE = "https://n8n.test"
KEY = "test-key"

PROJECT_DATA = {"id": "p1", "name": "My Project", "type": "team"}
LIST_DATA = {"data": [PROJECT_DATA], "nextCursor": None}
MEMBER_DATA = {
    "id": "u1",
    "email": "alice@example.com",
    "role": "project:admin",
    "firstName": "Alice",
    "lastName": "Smith",
}
MEMBERS_LIST = {"data": [MEMBER_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


async def test_list(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects", json=LIST_DATA)
    page = await client.projects.list()
    assert page.data[0].name == "My Project"


async def test_create(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects",
        method="POST",
        status_code=201,
    )
    result = await client.projects.create(Project(name="My Project"))
    assert result is None


async def test_update(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects/p1", method="PUT", status_code=204
    )
    await client.projects.update("p1", Project(name="Updated"))


async def test_delete(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects/p1", method="DELETE", status_code=204
    )
    await client.projects.delete("p1")


async def test_list_users(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects/p1/users", json=MEMBERS_LIST)
    page = await client.projects.list_users("p1")
    assert page.data[0].email == "alice@example.com"


async def test_add_users(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects/p1/users", method="POST", status_code=200
    )
    await client.projects.add_users(
        "p1", [ProjectUserRelation(user_id="u1", role="project:member")]
    )
    req = httpx_mock.get_request()
    body = json.loads(req.content)
    assert body[0]["userId"] == "u1"


async def test_remove_user(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects/p1/users/u1", method="DELETE", status_code=204
    )
    await client.projects.remove_user("p1", "u1")


async def test_change_user_role(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/projects/p1/users/u1", method="PATCH", status_code=204
    )
    await client.projects.change_user_role("p1", "u1", "project:viewer")
    req = httpx_mock.get_request()
    body = json.loads(req.content)
    assert body["role"] == "project:viewer"


async def test_list_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [PROJECT_DATA], "nextCursor": "p2"}
    p2 = {"data": [{**PROJECT_DATA, "id": "p2"}], "nextCursor": None}
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects", json=p1)
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects?cursor=p2", json=p2)
    results = await client.projects.list_all().collect()
    assert len(results) == 2


async def test_list_users_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [MEMBER_DATA], "nextCursor": "p2"}
    p2 = {
        "data": [{**MEMBER_DATA, "id": "u2", "email": "bob@example.com"}],
        "nextCursor": None,
    }
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects/p1/users", json=p1)
    httpx_mock.add_response(url=f"{BASE}/api/v1/projects/p1/users?cursor=p2", json=p2)
    results = await client.projects.list_users_all("p1").collect()
    assert len(results) == 2
