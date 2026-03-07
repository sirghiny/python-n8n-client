"""Executions resource tests."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.exceptions import NotFoundError
from n8n.models.executions import ExecutionStatus, StopManyRequest, StopManyStatus

BASE = "https://n8n.test"
KEY = "test-key"

EX_DATA = {
    "id": 1001,
    "finished": True,
    "mode": "manual",
    "status": "success",
    "startedAt": "2024-01-01T00:00:00Z",
    "stoppedAt": "2024-01-01T00:00:01Z",
    "workflowId": 42,
}
LIST_DATA = {"data": [EX_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


class TestExecutionsList:
    async def test_list(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/executions", json=LIST_DATA)
        page = await client.executions.list()
        assert page.data[0].id == 1001

    async def test_list_with_status_filter(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions?status=error", json=LIST_DATA
        )
        page = await client.executions.list(status="error")
        assert page.data


class TestExecutionsGet:
    async def test_get(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(url=f"{BASE}/api/v1/executions/1001", json=EX_DATA)
        ex = await client.executions.get(1001)
        assert ex.status == ExecutionStatus.success

    async def test_get_not_found(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/9999",
            status_code=404,
            json={"message": "Not found"},
        )
        with pytest.raises(NotFoundError):
            await client.executions.get(9999)


class TestExecutionsDelete:
    async def test_delete(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001", method="DELETE", json=EX_DATA
        )
        ex = await client.executions.delete(1001)
        assert ex.id == 1001


class TestExecutionsRetry:
    async def test_retry(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001/retry", method="POST", json=EX_DATA
        )
        ex = await client.executions.retry(1001, load_workflow=True)
        assert ex.id == 1001
        req = httpx_mock.get_request()
        body = json.loads(req.content)
        assert body["loadWorkflow"] is True


class TestExecutionsRetryNobody:
    async def test_retry_without_load_workflow(self, client, httpx_mock: HTTPXMock):
        """retry() with no load_workflow sends no body."""
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001/retry", method="POST", json=EX_DATA
        )
        ex = await client.executions.retry(1001)
        assert ex.id == 1001
        req = httpx_mock.get_request()
        assert req.content == b""


class TestExecutionsStop:
    async def test_stop(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001/stop", method="POST", json=EX_DATA
        )
        ex = await client.executions.stop(1001)
        assert ex.id == 1001

    async def test_stop_many(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/stop", method="POST", json={"stopped": 3}
        )
        result = await client.executions.stop_many(
            StopManyRequest(status=[StopManyStatus.running])
        )
        assert result["stopped"] == 3


class TestExecutionsTags:
    async def test_get_tags(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001/tags",
            json=[{"id": "t1", "name": "prod"}],
        )
        tags = await client.executions.get_tags(1001)
        assert tags[0].name == "prod"

    async def test_update_tags(self, client, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/api/v1/executions/1001/tags",
            method="PUT",
            json=[{"id": "t1", "name": "prod"}],
        )
        tags = await client.executions.update_tags(1001, ["t1"])
        assert tags[0].id == "t1"


class TestExecutionsListAll:
    async def test_list_all(self, client, httpx_mock: HTTPXMock):
        p1 = {"data": [EX_DATA], "nextCursor": "p2"}
        p2 = {"data": [{**EX_DATA, "id": 1002}], "nextCursor": None}
        httpx_mock.add_response(url=f"{BASE}/api/v1/executions", json=p1)
        httpx_mock.add_response(url=f"{BASE}/api/v1/executions?cursor=p2", json=p2)
        results = await client.executions.list_all().collect()
        assert len(results) == 2
