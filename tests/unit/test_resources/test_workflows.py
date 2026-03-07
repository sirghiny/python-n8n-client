"""Workflows resource: all 11 methods."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.exceptions import NotFoundError
from n8n.models.workflows import Workflow

BASE = "https://n8n.test"
KEY = "test-key"

WF_DATA = {
    "id": "wf1",
    "name": "My Workflow",
    "active": False,
    "nodes": [],
    "connections": {},
    "settings": {},
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z",
}
LIST_DATA = {"data": [WF_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


class TestWorkflowsList:
    async def test_list(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/workflows", json=LIST_DATA)
        page = await client.workflows.list()
        assert len(page.data) == 1
        assert page.data[0].id == "wf1"

    async def test_list_with_filter(
        self, client: AsyncN8nClient, httpx_mock: HTTPXMock
    ):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows?active=true", json=LIST_DATA
        )
        page = await client.workflows.list(active=True)
        assert page.data


class TestWorkflowsGet:
    async def test_get(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/workflows/wf1", json=WF_DATA)
        wf = await client.workflows.get("wf1")
        assert wf.id == "wf1"

    async def test_get_not_found(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/missing",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.workflows.get("missing")


class TestWorkflowsCreate:
    async def test_create(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows", method="POST", json=WF_DATA
        )
        wf = await client.workflows.create(Workflow(name="My Workflow"))
        assert wf.id == "wf1"
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body["name"] == "My Workflow"


class TestWorkflowsUpdate:
    async def test_update(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        updated = {**WF_DATA, "name": "Updated"}
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1", method="PUT", json=updated
        )
        wf = await client.workflows.update("wf1", Workflow(name="Updated"))
        assert wf.name == "Updated"


class TestWorkflowsDelete:
    async def test_delete(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1", method="DELETE", json=WF_DATA
        )
        wf = await client.workflows.delete("wf1")
        assert wf.id == "wf1"


class TestWorkflowsActivate:
    async def test_activate(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        active_wf = {**WF_DATA, "active": True}
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/activate", method="POST", json=active_wf
        )
        wf = await client.workflows.activate("wf1")
        assert wf.active is True

    async def test_deactivate(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/deactivate", method="POST", json=WF_DATA
        )
        wf = await client.workflows.deactivate("wf1")
        assert wf.active is False


class TestWorkflowsTags:
    async def test_get_tags(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/tags",
            json=[{"id": "t1", "name": "prod"}],
        )
        tags = await client.workflows.get_tags("wf1")
        assert tags[0].name == "prod"

    async def test_update_tags(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/tags",
            method="PUT",
            json=[{"id": "t1", "name": "prod"}],
        )
        tags = await client.workflows.update_tags("wf1", ["t1"])
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body == [{"id": "t1"}]
        assert tags[0].id == "t1"


class TestWorkflowsGetVersion:
    async def test_get_version(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        version_data = {
            "versionId": "v1",
            "workflowId": "wf1",
            "nodes": [],
            "connections": {},
            "authors": "Alice",
            "createdAt": "2024-01-01T00:00:00Z",
        }
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/v1", json=version_data
        )
        version = await client.workflows.get_version("wf1", "v1")
        assert version.version_id == "v1"
        assert version.workflow_id == "wf1"


class TestWorkflowsTransfer:
    async def test_transfer(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        import json

        httpx_mock.add_response(
            url=f"{BASE}/api/v1/workflows/wf1/transfer", method="PUT", status_code=200
        )
        await client.workflows.transfer("wf1", "project-99")
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body["destinationProjectId"] == "project-99"


class TestWorkflowsListAll:
    async def test_list_all(self, client: AsyncN8nClient, httpx_mock: HTTPXMock):
        p1 = {"data": [WF_DATA], "nextCursor": "p2"}
        p2 = {"data": [{**WF_DATA, "id": "wf2"}], "nextCursor": None}
        httpx_mock.add_response(url=f"{BASE}/api/v1/workflows", json=p1)
        httpx_mock.add_response(url=f"{BASE}/api/v1/workflows?cursor=p2", json=p2)
        results = await client.workflows.list_all().collect()
        assert len(results) == 2
