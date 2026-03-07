"""Credentials resource tests."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.exceptions import NotFoundError
from n8n.models.credentials import Credential, CredentialUpdate

BASE = "https://n8n.test"
KEY = "test-key"

CRED_RESPONSE = {
    "id": "c1",
    "name": "GitHub Token",
    "type": "githubApi",
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z",
}
LIST_DATA = {
    "data": [{**CRED_RESPONSE, "shared": []}],
    "nextCursor": None,
}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


class TestCredentialsList:
    async def test_list(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/credentials", json=LIST_DATA)
        page = await client.credentials.list()
        assert page.data[0].name == "GitHub Token"


class TestCredentialsCreate:
    async def test_create(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials", method="POST", json=CRED_RESPONSE
        )
        cred = await client.credentials.create(
            Credential(name="GitHub Token", type="githubApi", data={"token": "abc"})
        )
        assert cred.id == "c1"
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body["name"] == "GitHub Token"
        assert body["type"] == "githubApi"


class TestCredentialsUpdate:
    async def test_update(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials/c1", method="PATCH", json=CRED_RESPONSE
        )
        resp = await client.credentials.update("c1", CredentialUpdate(name="New Name"))
        assert resp.id == "c1"

    async def test_update_not_found(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials/missing",
            method="PATCH",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.credentials.update("missing", CredentialUpdate(name="x"))


class TestCredentialsDelete:
    async def test_delete(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials/c1",
            method="DELETE",
            json={"id": "c1", "name": "GitHub Token", "type": "githubApi", "data": {}},
        )
        cred = await client.credentials.delete("c1")
        assert cred.id == "c1"


class TestCredentialsGetSchema:
    async def test_get_schema(self, client, httpx_mock: HTTPXMock):
        schema = {"type": "object", "properties": {"token": {"type": "string"}}}
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials/schema/githubApi", json=schema
        )
        result = await client.credentials.get_schema("githubApi")
        assert result["type"] == "object"


class TestCredentialsListAll:
    async def test_list_all(self, client, httpx_mock: HTTPXMock):
        p1 = {"data": [{**CRED_RESPONSE, "shared": []}], "nextCursor": "p2"}
        p2 = {"data": [{**CRED_RESPONSE, "id": "c2", "shared": []}], "nextCursor": None}
        httpx_mock.add_response(url=f"{BASE}/api/v1/credentials", json=p1)
        httpx_mock.add_response(url=f"{BASE}/api/v1/credentials?cursor=p2", json=p2)
        results = await client.credentials.list_all().collect()
        assert len(results) == 2


class TestCredentialsTransfer:
    async def test_transfer(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/credentials/c1/transfer", method="PUT", status_code=200
        )
        await client.credentials.transfer("c1", "project-456")
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body["destinationProjectId"] == "project-456"
