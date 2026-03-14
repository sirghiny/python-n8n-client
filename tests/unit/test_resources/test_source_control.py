"""Source control resource tests."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock

from n8n.models.source_control import PullRequest

BASE = "https://n8n.test"

IMPORT_RESULT = {
    "variables": {"SMTP_HOST": [], "DB_URL": []},
    "tags": {"prod": [], "dev": []},
    "workflows": [{"id": "wf1", "name": "My Workflow"}],
    "credentials": [{"id": "c1", "name": "GitHub"}],
}


async def test_pull(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/source-control/pull",
        method="POST",
        json=IMPORT_RESULT,
    )
    result = await client.source_control.pull(PullRequest(force=False))
    assert result.variables["SMTP_HOST"] == []
    assert len(result.workflows) == 1
    assert result.workflows[0]["name"] == "My Workflow"


async def test_pull_with_force(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/source-control/pull",
        method="POST",
        json=IMPORT_RESULT,
    )
    await client.source_control.pull(PullRequest(force=True))
    req = httpx_mock.get_request()
    body = json.loads(req.content)
    assert body["force"] is True
