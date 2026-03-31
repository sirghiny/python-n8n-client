"""Discover resource tests."""

from __future__ import annotations

from pytest_httpx import HTTPXMock

BASE = "https://n8n.test"

DISCOVER_RESPONSE = {
    "data": {
        "scopes": ["workflow:read"],
        "resources": {
            "workflow": {
                "operations": ["read", "list"],
                "endpoints": [
                    {"method": "GET", "path": "/workflows", "operationId": "getWorkflows"}
                ],
            }
        },
        "filters": {},
        "specUrl": "https://docs.n8n.io/api/v1/openapi.yml",
    }
}


async def test_get_no_params(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/discover", method="GET", json=DISCOVER_RESPONSE)
    resp = await client.discover.get()
    assert resp.data is not None
    assert resp.data.scopes == ["workflow:read"]
    assert "workflow" in resp.data.resources


async def test_get_with_include(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/discover?include=schemas", method="GET", json=DISCOVER_RESPONSE
    )
    resp = await client.discover.get(include="schemas")
    assert resp.data is not None


async def test_get_with_resource_filter(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/discover?resource=workflow", method="GET", json=DISCOVER_RESPONSE
    )
    resp = await client.discover.get(resource="workflow")
    assert resp.data is not None


async def test_get_with_operation_filter(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/discover?operation=read", method="GET", json=DISCOVER_RESPONSE
    )
    resp = await client.discover.get(operation="read")
    assert resp.data is not None
