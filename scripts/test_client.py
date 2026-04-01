"""Integration test: exercises python-n8n against a live n8n instance.

Results persist in n8n for manual inspection (nothing is deleted).
Tests both AsyncN8nClient and N8nClient (sync wrapper).

Requires:
    N8N_BASE_URL=http://localhost:5678
    N8N_API_KEY=your-api-key
"""

from __future__ import annotations

import asyncio
import os
import sys
import uuid

import httpx

from n8n.builder import WorkflowBuilder
from n8n.client import AsyncN8nClient, N8nClient
from n8n.exceptions import N8nError
from n8n.models.credentials import CredentialCreate
from n8n.models.tags import Tag
from n8n.models.workflows import Workflow, WorkflowSettings

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"


def label(name: str, status: str, detail: str = "") -> None:
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {name}{suffix}")


# ---------------------------------------------------------------------------
# Async tests
# ---------------------------------------------------------------------------


async def test_async_tags(client: AsyncN8nClient) -> None:
    name = "async_tags"
    try:
        uid = uuid.uuid4().hex[:8]
        tag = await client.tags.create(Tag(name=f"integ-{uid}"))
        assert tag.id is not None

        page = await client.tags.list(limit=100)
        assert any(t.id == tag.id for t in page.data)

        fetched = await client.tags.get(tag.id)
        assert fetched.name == tag.name

        updated = await client.tags.update(tag.id, Tag(name=f"integ-{uid}-v2"))
        assert updated.name == f"integ-{uid}-v2"

        label(name, PASS, f"tag_id={tag.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


async def test_async_workflows(client: AsyncN8nClient) -> None:
    name = "async_workflows"
    try:
        wf = await client.workflows.create(
            Workflow(
                name=f"Async Integration {uuid.uuid4().hex[:6]}",
                nodes=[],
                connections={},
                settings=WorkflowSettings(timezone="UTC"),
            )
        )
        assert wf.id is not None

        page = await client.workflows.list(limit=100)
        assert any(w.id == wf.id for w in page.data)

        fetched = await client.workflows.get(wf.id)
        assert fetched.name == wf.name

        label(name, PASS, f"workflow_id={wf.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


async def test_async_workflow_execution(client: AsyncN8nClient, base_url: str) -> None:
    name = "async_workflow_execution"
    try:
        webhook_path = f"integ-{uuid.uuid4().hex[:8]}"

        wf_model = (
            WorkflowBuilder(f"Async Webhook {webhook_path}")
            .add_node(
                name="Trigger",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 300),
                parameters={
                    "httpMethod": "POST",
                    "path": webhook_path,
                    "responseMode": "onReceived",
                },
            )
            .add_node(
                name="Process",
                type="n8n-nodes-base.code",
                type_version=2,
                position=(300, 300),
                parameters={
                    "mode": "runOnceForAllItems",
                    "jsCode": (
                        "await new Promise(r => setTimeout(r, 1000));\n"
                        "return [{ json: { status: 'ok', ts: Date.now() } }];"
                    ),
                },
            )
            .connect("Trigger", "Process")
            .settings(timezone="UTC")
            .build()
        )

        wf = await client.workflows.create(wf_model)
        assert wf.id is not None

        activated = await client.workflows.activate(wf.id)
        assert activated.active is True

        async with httpx.AsyncClient() as http:
            resp = await http.post(
                f"{base_url}/webhook/{webhook_path}",
                json={"hello": "async-integration"},
                timeout=5.0,
            )
        assert resp.status_code == 200

        deadline = asyncio.get_event_loop().time() + 15
        execution = None
        while asyncio.get_event_loop().time() < deadline:
            page = await client.executions.list(workflow_id=wf.id, limit=5)
            for ex in page.data:
                if ex.status in ("success", "error"):
                    execution = ex
                    break
            if execution:
                break
            await asyncio.sleep(0.5)

        assert execution is not None, "No execution completed within 15s"
        assert execution.status == "success", f"Execution status: {execution.status}"

        label(name, PASS, f"workflow_id={wf.id}, execution_id={execution.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


async def test_async_credentials(client: AsyncN8nClient) -> None:
    name = "async_credentials"
    try:
        cred = await client.credentials.create(
            CredentialCreate(
                name=f"Async Cred {uuid.uuid4().hex[:6]}",
                type="httpHeaderAuth",
                data={"name": "X-Test-Header", "value": "test-value"},
            )
        )
        assert cred.id is not None

        page = await client.credentials.list(limit=50)
        assert any(c.id == cred.id for c in page.data)

        label(name, PASS, f"credential_id={cred.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


async def test_async_audit(client: AsyncN8nClient) -> None:
    name = "async_audit"
    try:
        report = await client.audit.generate()
        assert report is not None
        label(name, PASS)
    except Exception as e:
        label(name, FAIL, str(e))
        raise


# ---------------------------------------------------------------------------
# Sync tests
# ---------------------------------------------------------------------------


def test_sync_tags(client: N8nClient) -> None:
    name = "sync_tags"
    try:
        uid = uuid.uuid4().hex[:8]
        tag = client.tags.create(Tag(name=f"integ-sync-{uid}"))
        assert tag.id is not None

        page = client.tags.list(limit=100)
        assert any(t.id == tag.id for t in page.data)

        fetched = client.tags.get(tag.id)
        assert fetched.name == tag.name

        updated = client.tags.update(tag.id, Tag(name=f"integ-sync-{uid}-v2"))
        assert updated.name == f"integ-sync-{uid}-v2"

        label(name, PASS, f"tag_id={tag.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


def test_sync_workflows(client: N8nClient) -> None:
    name = "sync_workflows"
    try:
        wf = client.workflows.create(
            Workflow(
                name=f"Sync Integration {uuid.uuid4().hex[:6]}",
                nodes=[],
                connections={},
                settings=WorkflowSettings(timezone="UTC"),
            )
        )
        assert wf.id is not None

        page = client.workflows.list(limit=100)
        assert any(w.id == wf.id for w in page.data)

        fetched = client.workflows.get(wf.id)
        assert fetched.name == wf.name

        label(name, PASS, f"workflow_id={wf.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


def test_sync_workflow_execution(client: N8nClient, base_url: str) -> None:
    name = "sync_workflow_execution"
    try:
        webhook_path = f"integ-sync-{uuid.uuid4().hex[:8]}"

        wf_model = (
            WorkflowBuilder(f"Sync Webhook {webhook_path}")
            .add_node(
                name="Trigger",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 300),
                parameters={
                    "httpMethod": "POST",
                    "path": webhook_path,
                    "responseMode": "onReceived",
                },
            )
            .add_node(
                name="Process",
                type="n8n-nodes-base.code",
                type_version=2,
                position=(300, 300),
                parameters={
                    "mode": "runOnceForAllItems",
                    "jsCode": (
                        "await new Promise(r => setTimeout(r, 1000));\n"
                        "return [{ json: { status: 'ok', ts: Date.now() } }];"
                    ),
                },
            )
            .connect("Trigger", "Process")
            .settings(timezone="UTC")
            .build()
        )

        wf = client.workflows.create(wf_model)
        assert wf.id is not None

        activated = client.workflows.activate(wf.id)
        assert activated.active is True

        resp = httpx.post(
            f"{base_url}/webhook/{webhook_path}",
            json={"hello": "sync-integration"},
            timeout=5.0,
        )
        assert resp.status_code == 200

        import time

        deadline = time.monotonic() + 15
        execution = None
        while time.monotonic() < deadline:
            page = client.executions.list(workflow_id=wf.id, limit=5)
            for ex in page.data:
                if ex.status in ("success", "error"):
                    execution = ex
                    break
            if execution:
                break
            time.sleep(0.5)

        assert execution is not None, "No execution completed within 15s"
        assert execution.status == "success", f"Execution status: {execution.status}"

        label(name, PASS, f"workflow_id={wf.id}, execution_id={execution.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


def test_sync_credentials(client: N8nClient) -> None:
    name = "sync_credentials"
    try:
        cred = client.credentials.create(
            CredentialCreate(
                name=f"Sync Cred {uuid.uuid4().hex[:6]}",
                type="httpHeaderAuth",
                data={"name": "X-Test-Header", "value": "test-value"},
            )
        )
        assert cred.id is not None

        page = client.credentials.list(limit=50)
        assert any(c.id == cred.id for c in page.data)

        label(name, PASS, f"credential_id={cred.id}")
    except Exception as e:
        label(name, FAIL, str(e))
        raise


def test_sync_audit(client: N8nClient) -> None:
    name = "sync_audit"
    try:
        report = client.audit.generate()
        assert report is not None
        label(name, PASS)
    except Exception as e:
        label(name, FAIL, str(e))
        raise


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


async def run_async_tests(base_url: str, api_key: str) -> int:
    failures = 0
    async with AsyncN8nClient(base_url=base_url, api_key=api_key) as client:
        for coro in [
            test_async_tags(client),
            test_async_workflows(client),
            test_async_workflow_execution(client, base_url),
            test_async_credentials(client),
            test_async_audit(client),
        ]:
            try:
                await coro
            except (N8nError, AssertionError):
                failures += 1
            except Exception as e:
                print(f"  [UNEXPECTED] {e}")
                failures += 1
    return failures


def run_sync_tests(base_url: str, api_key: str) -> int:
    failures = 0
    with N8nClient(base_url=base_url, api_key=api_key) as client:
        for test_fn in [
            lambda: test_sync_tags(client),
            lambda: test_sync_workflows(client),
            lambda: test_sync_workflow_execution(client, base_url),
            lambda: test_sync_credentials(client),
            lambda: test_sync_audit(client),
        ]:
            try:
                test_fn()
            except (N8nError, AssertionError):
                failures += 1
            except Exception as e:
                print(f"  [UNEXPECTED] {e}")
                failures += 1
    return failures


def main() -> int:
    base_url = os.environ.get("N8N_BASE_URL")
    api_key = os.environ.get("N8N_API_KEY")

    if not base_url or not api_key:
        print("ERROR: N8N_BASE_URL and N8N_API_KEY must be set")
        return 1

    print("\n  python-n8n integration test")
    print(f"  target: {base_url}\n")

    print("  --- AsyncN8nClient ---")
    async_failures = asyncio.run(run_async_tests(base_url, api_key))

    print("\n  --- N8nClient (sync) ---")
    sync_failures = run_sync_tests(base_url, api_key)

    total = async_failures + sync_failures
    print()
    if total:
        print(f"  {total} test(s) failed")
        return 1
    else:
        print("  All tests passed. Results are persisted in n8n.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
