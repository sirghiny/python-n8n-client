from __future__ import annotations

import httpx

from n8n._version import __version__
from n8n.exceptions import ConnectionError, raise_for_status


class HttpClient:
    """Thin async HTTP client for the n8n API."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = 30.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        api_base = base_url.rstrip("/") + "/api/v1"
        default_headers = {
            "X-N8N-API-KEY": api_key,
            "User-Agent": f"python-n8n/{__version__}",
        }
        if http_client is not None:
            self._client = http_client
        else:
            self._client = httpx.AsyncClient(
                base_url=api_base,
                headers=default_headers,
                timeout=timeout,
            )

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: dict | list | None = None,
    ) -> httpx.Response:
        # Strip None query params
        clean_params = (
            {k: v for k, v in params.items() if v is not None} if params else None
        )
        try:
            response = await self._client.request(
                method,
                path,
                params=clean_params,
                json=json,
            )
        except httpx.RequestError as exc:
            raise ConnectionError(
                message=f"Request failed: {exc}",
                cause=exc,
            ) from exc
        raise_for_status(response)
        return response

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "HttpClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()
