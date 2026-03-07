from __future__ import annotations

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient

BASE_URL = "https://n8n.test"
API_KEY = "test-api-key"


@pytest.fixture
def client(httpx_mock: HTTPXMock) -> AsyncN8nClient:
    """AsyncN8nClient backed by pytest-httpx mock transport."""

    transport = httpx_mock  # noqa: F841  — registered via fixture
    return AsyncN8nClient(base_url=BASE_URL, api_key=API_KEY)


def tag_payload(**overrides: object) -> dict:
    base = {
        "id": "abc123",
        "name": "production",
        "createdAt": "2024-01-01T00:00:00Z",
        "updatedAt": "2024-01-01T00:00:00Z",
    }
    base.update(overrides)
    return base


def workflow_payload(**overrides: object) -> dict:
    base = {
        "id": "wf1",
        "name": "Test Workflow",
        "active": False,
        "nodes": [],
        "connections": {},
        "settings": {},
        "createdAt": "2024-01-01T00:00:00Z",
        "updatedAt": "2024-01-01T00:00:00Z",
    }
    base.update(overrides)
    return base
