"""Audit resource tests."""

from __future__ import annotations

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.models.audit import AuditOptions

BASE = "https://n8n.test"
KEY = "test-key"


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


async def test_generate_no_body(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/audit", method="POST", json={"Credentials Risk Report": {}}
    )
    report = await client.audit.generate()
    assert report.model_extra.get("Credentials Risk Report") is not None


async def test_generate_with_options(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/audit", method="POST", json={})
    await client.audit.generate(
        AuditOptions(additional_options={"categories": ["credentials"]})
    )
    req = httpx_mock.get_request()
    import json

    body = json.loads(req.content)
    assert "additionalOptions" in body
