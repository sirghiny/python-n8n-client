"""E2E test fixtures — requires a live n8n instance.

Set environment variables before running:
    N8N_BASE_URL=http://localhost:5678
    N8N_API_KEY=your-api-key

Run with: pytest -m e2e tests/e2e
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest

from n8n.client import AsyncN8nClient


@pytest.fixture(scope="session")
def e2e_base_url() -> str:
    url = os.environ.get("N8N_BASE_URL")
    if not url:
        pytest.skip("N8N_BASE_URL not set — skipping e2e tests")
    return url


@pytest.fixture(scope="session")
def e2e_api_key() -> str:
    key = os.environ.get("N8N_API_KEY")
    if not key:
        pytest.skip("N8N_API_KEY not set — skipping e2e tests")
    return key


@pytest.fixture
async def live_client(
    e2e_base_url: str, e2e_api_key: str
) -> AsyncIterator[AsyncN8nClient]:
    async with AsyncN8nClient(base_url=e2e_base_url, api_key=e2e_api_key) as client:
        yield client
