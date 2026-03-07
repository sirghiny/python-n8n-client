"""Test HTTP client and exception mapping."""

from __future__ import annotations

import httpx
import pytest
from pytest_httpx import HTTPXMock

from n8n._http import HttpClient
from n8n.exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    ConnectionError,
    ForbiddenError,
    N8nError,
    NotFoundError,
    ServerError,
)

BASE_URL = "https://n8n.test"
API_KEY = "test-key"


@pytest.fixture
def http(httpx_mock: HTTPXMock) -> HttpClient:
    return HttpClient(base_url=BASE_URL, api_key=API_KEY)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status_code,exc_class",
    [
        (400, BadRequestError),
        (401, AuthenticationError),
        (403, ForbiddenError),
        (404, NotFoundError),
        (409, ConflictError),
        (500, ServerError),
    ],
)
async def test_status_code_mapping(
    http: HttpClient,
    httpx_mock: HTTPXMock,
    status_code: int,
    exc_class: type,
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/api/v1/tags",
        status_code=status_code,
        json={"message": "error detail"},
    )
    with pytest.raises(exc_class) as exc_info:
        await http.request("GET", "/tags")
    assert exc_info.value.status_code == status_code
    assert exc_info.value.response is not None


@pytest.mark.asyncio
async def test_successful_request(http: HttpClient, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/api/v1/tags",
        status_code=200,
        json={"data": [], "nextCursor": None},
    )
    response = await http.request("GET", "/tags")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_api_key_header_sent(http: HttpClient, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/api/v1/tags",
        status_code=200,
        json={},
    )
    await http.request("GET", "/tags")
    request = httpx_mock.get_request()
    assert request.headers["x-n8n-api-key"] == API_KEY


@pytest.mark.asyncio
async def test_unknown_status_code_raises_base_error(
    http: HttpClient, httpx_mock: HTTPXMock
):
    """Unmapped status codes (e.g. 422) raise the base N8nError."""
    httpx_mock.add_response(
        url=f"{BASE_URL}/api/v1/tags",
        status_code=422,
        json={"message": "Unprocessable"},
    )
    with pytest.raises(N8nError) as exc_info:
        await http.request("GET", "/tags")
    assert exc_info.value.status_code == 422
    assert exc_info.value.message == "Unprocessable"


@pytest.mark.asyncio
async def test_non_json_error_body_uses_text(http: HttpClient, httpx_mock: HTTPXMock):
    """Non-JSON error responses fall back to raw response text."""
    httpx_mock.add_response(
        url=f"{BASE_URL}/api/v1/tags",
        status_code=500,
        content=b"Internal Server Error",
        headers={"content-type": "text/plain"},
    )
    with pytest.raises(N8nError) as exc_info:
        await http.request("GET", "/tags")
    assert "Internal Server Error" in exc_info.value.message


@pytest.mark.asyncio
async def test_network_error_raises_connection_error(httpx_mock: HTTPXMock):
    """Transport-level errors are wrapped in ConnectionError."""
    httpx_mock.add_exception(httpx.ConnectError("refused"))
    http = HttpClient(base_url=BASE_URL, api_key=API_KEY)
    with pytest.raises(ConnectionError, match="Request failed"):
        await http.request("GET", "/tags")


@pytest.mark.asyncio
async def test_custom_http_client_is_used():
    """Passing a pre-built AsyncClient uses it directly (no new client created)."""
    inner = httpx.AsyncClient(base_url=f"{BASE_URL}/api/v1")
    http = HttpClient(base_url=BASE_URL, api_key=API_KEY, http_client=inner)
    assert http._client is inner
    await inner.aclose()


@pytest.mark.asyncio
async def test_aclose(http: HttpClient, httpx_mock: HTTPXMock):
    await http.aclose()  # should not raise


@pytest.mark.asyncio
async def test_context_manager(httpx_mock: HTTPXMock):
    async with HttpClient(base_url=BASE_URL, api_key=API_KEY) as http:
        httpx_mock.add_response(url=f"{BASE_URL}/api/v1/tags", json={})
        resp = await http.request("GET", "/tags")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Exception class tests
# ---------------------------------------------------------------------------


def test_n8n_error_repr():
    err = N8nError("something failed", status_code=404)
    r = repr(err)
    assert "404" in r
    assert "something failed" in r


def test_connection_error_stores_cause():
    cause = OSError("timed out")
    err = ConnectionError("Request failed: timed out", cause=cause)
    assert err.__cause__ is cause
    assert err.status_code is None
