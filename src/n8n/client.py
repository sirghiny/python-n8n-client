from __future__ import annotations

import asyncio
import os

import httpx

from n8n._http import HttpClient
from n8n._pagination import AsyncPaginator, Paginator
from n8n.resources.audit import AuditResource
from n8n.resources.credentials import CredentialsResource
from n8n.resources.data_tables import DataTablesResource
from n8n.resources.discover import DiscoverResource
from n8n.resources.executions import ExecutionsResource
from n8n.resources.projects import ProjectsResource
from n8n.resources.source_control import SourceControlResource
from n8n.resources.tags import TagsResource
from n8n.resources.users import UsersResource
from n8n.resources.variables import VariablesResource
from n8n.resources.workflows import WorkflowsResource


class AsyncN8nClient:
    """Async client for the n8n API. Use as an async context manager to ensure
    proper connection pool cleanup."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 30.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        resolved_url = base_url or os.environ.get("N8N_BASE_URL")
        resolved_key = api_key or os.environ.get("N8N_API_KEY")
        if not resolved_url:
            raise ValueError(
                "base_url is required — pass it or set the N8N_BASE_URL environment variable."
            )
        if not resolved_key:
            raise ValueError(
                "api_key is required — pass it or set the N8N_API_KEY environment variable."
            )

        self._http = HttpClient(
            base_url=resolved_url,
            api_key=resolved_key,
            timeout=timeout,
            http_client=http_client,
        )

        self.audit = AuditResource(self._http)
        self.credentials = CredentialsResource(self._http)
        self.data_tables = DataTablesResource(self._http)
        self.discover = DiscoverResource(self._http)
        self.executions = ExecutionsResource(self._http)
        self.projects = ProjectsResource(self._http)
        self.source_control = SourceControlResource(self._http)
        self.tags = TagsResource(self._http)
        self.users = UsersResource(self._http)
        self.variables = VariablesResource(self._http)
        self.workflows = WorkflowsResource(self._http)

    async def __aenter__(self) -> AsyncN8nClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self._http.aclose()

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._http.aclose()


class N8nClient:
    """Sync wrapper around AsyncN8nClient.

    Each method call runs the coroutine in a dedicated event loop.
    For long-running scripts consider using ``AsyncN8nClient`` directly.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._loop = asyncio.new_event_loop()
        self._async_client = AsyncN8nClient(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
        )

        self.audit = _SyncProxy(self._async_client.audit, self._loop)
        self.credentials = _SyncProxy(self._async_client.credentials, self._loop)
        self.data_tables = _SyncProxy(self._async_client.data_tables, self._loop)
        self.discover = _SyncProxy(self._async_client.discover, self._loop)
        self.executions = _SyncProxy(self._async_client.executions, self._loop)
        self.projects = _SyncProxy(self._async_client.projects, self._loop)
        self.source_control = _SyncProxy(self._async_client.source_control, self._loop)
        self.tags = _SyncProxy(self._async_client.tags, self._loop)
        self.users = _SyncProxy(self._async_client.users, self._loop)
        self.variables = _SyncProxy(self._async_client.variables, self._loop)
        self.workflows = _SyncProxy(self._async_client.workflows, self._loop)

    def close(self) -> None:
        """Close the underlying HTTP connection pool and event loop."""
        self._loop.run_until_complete(self._async_client.aclose())
        self._loop.close()

    def __enter__(self) -> N8nClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


class _SyncProxy:
    """Wraps an async resource and makes its coroutine methods synchronous."""

    def __init__(self, resource: object, loop: asyncio.AbstractEventLoop) -> None:
        self._resource = resource
        self._loop = loop

    def __getattr__(self, name: str) -> object:
        attr = getattr(self._resource, name)
        if asyncio.iscoroutinefunction(attr):

            def sync_wrapper(*args: object, **kwargs: object) -> object:
                return self._loop.run_until_complete(attr(*args, **kwargs))

            return sync_wrapper
        if callable(attr):
            loop = self._loop

            def wrapper(*args: object, **kwargs: object) -> object:
                result = attr(*args, **kwargs)
                if isinstance(result, AsyncPaginator):
                    return Paginator(result._fetch_page, loop=loop, **result._params)
                return result

            return wrapper
        return attr
