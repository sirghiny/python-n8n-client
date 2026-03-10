"""Tests for AsyncN8nClient, N8nClient, and _SyncProxy."""

from __future__ import annotations

import asyncio

import pytest

from n8n.client import AsyncN8nClient, N8nClient, _SyncProxy

BASE = "https://n8n.test"
KEY = "test-key"


# ---------------------------------------------------------------------------
# AsyncN8nClient — init / env vars
# ---------------------------------------------------------------------------


class TestAsyncN8nClientInit:
    async def test_explicit_args(self):
        client = AsyncN8nClient(base_url=BASE, api_key=KEY)
        assert client._http is not None

    async def test_env_var_fallback(self, monkeypatch):
        monkeypatch.setenv("N8N_BASE_URL", BASE)
        monkeypatch.setenv("N8N_API_KEY", KEY)
        client = AsyncN8nClient()
        assert client._http is not None

    async def test_missing_base_url_raises(self, monkeypatch):
        monkeypatch.delenv("N8N_BASE_URL", raising=False)
        with pytest.raises(ValueError, match="base_url"):
            AsyncN8nClient(api_key=KEY)

    async def test_missing_api_key_raises(self, monkeypatch):
        monkeypatch.delenv("N8N_API_KEY", raising=False)
        with pytest.raises(ValueError, match="api_key"):
            AsyncN8nClient(base_url=BASE)

    async def test_exposes_all_resources(self):
        client = AsyncN8nClient(base_url=BASE, api_key=KEY)
        for attr in (
            "audit",
            "credentials",
            "data_tables",
            "executions",
            "projects",
            "source_control",
            "tags",
            "users",
            "variables",
            "workflows",
        ):
            assert hasattr(client, attr), f"Missing resource: {attr}"


# ---------------------------------------------------------------------------
# AsyncN8nClient — context manager + aclose
# ---------------------------------------------------------------------------


class TestAsyncN8nClientContextManager:
    async def test_aclose_does_not_raise(self):
        client = AsyncN8nClient(base_url=BASE, api_key=KEY)
        await client.aclose()

    async def test_async_context_manager_returns_self(self):
        client = AsyncN8nClient(base_url=BASE, api_key=KEY)
        async with client as ctx:
            assert ctx is client

    async def test_async_context_manager_calls_aclose(self, monkeypatch):
        closed: list[bool] = []

        async def mock_aclose() -> None:
            closed.append(True)

        client = AsyncN8nClient(base_url=BASE, api_key=KEY)
        monkeypatch.setattr(client._http, "aclose", mock_aclose)
        async with client:
            pass
        assert closed == [True]


# ---------------------------------------------------------------------------
# N8nClient — sync wrapper
# ---------------------------------------------------------------------------


class TestN8nClientSync:
    def test_construction_exposes_resources(self):
        client = N8nClient(base_url=BASE, api_key=KEY)
        for attr in ("tags", "workflows", "executions", "credentials"):
            assert hasattr(client, attr)

    def test_enter_returns_self(self):
        client = N8nClient(base_url=BASE, api_key=KEY)
        assert client.__enter__() is client

    def test_context_manager(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            with N8nClient(base_url=BASE, api_key=KEY) as client:
                assert client is not None
        finally:
            loop.close()
            asyncio.set_event_loop(None)


# ---------------------------------------------------------------------------
# _SyncProxy
# ---------------------------------------------------------------------------


class TestSyncProxy:
    def test_wraps_coroutine_with_sync_callable(self):
        loop = asyncio.new_event_loop()

        class FakeResource:
            async def list(self) -> str:
                return "ok"

        proxy = _SyncProxy(FakeResource(), loop)
        wrapped = proxy.__getattr__("list")
        assert callable(wrapped)
        assert not asyncio.iscoroutinefunction(wrapped)
        loop.close()

    def test_passes_through_non_coroutine(self):
        loop = asyncio.new_event_loop()

        class FakeResource:
            limit = 100

            def helper(self) -> int:
                return 42

        proxy = _SyncProxy(FakeResource(), loop)
        assert proxy.__getattr__("limit") == 100
        assert callable(proxy.__getattr__("helper"))
        assert not asyncio.iscoroutinefunction(proxy.__getattr__("helper"))
        loop.close()
