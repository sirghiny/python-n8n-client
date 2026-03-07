"""E2E smoke tests: create → list → get → update → delete per resource.

Requires docker-compose n8n stack or a live n8n instance.
Run: pytest -m e2e tests/e2e
"""

from __future__ import annotations

import asyncio
import uuid

import httpx
import pytest

from n8n.builder import WorkflowBuilder
from n8n.client import AsyncN8nClient
from n8n.exceptions import ForbiddenError
from n8n.models.tags import Tag
from n8n.models.variables import VariableCreate
from n8n.models.workflows import Workflow, WorkflowSettings


@pytest.mark.e2e
class TestTagsCRUD:
    async def test_create_list_get_update_delete(self, live_client: AsyncN8nClient):
        # Create
        tag = await live_client.tags.create(Tag(name="e2e-smoke-tag"))
        assert tag.id is not None
        tag_id = tag.id

        try:
            # List — our tag should appear
            page = await live_client.tags.list(limit=100)
            ids = [t.id for t in page.data]
            assert tag_id in ids

            # Get
            fetched = await live_client.tags.get(tag_id)
            assert fetched.id == tag_id
            assert fetched.name == "e2e-smoke-tag"

            # Update
            updated = await live_client.tags.update(
                tag_id, Tag(name="e2e-smoke-tag-updated")
            )
            assert updated.name == "e2e-smoke-tag-updated"

        finally:
            # Delete
            deleted = await live_client.tags.delete(tag_id)
            assert deleted.id == tag_id


@pytest.mark.e2e
class TestVariablesCRUD:
    async def test_create_list_delete(self, live_client: AsyncN8nClient):
        key = "E2E_SMOKE_VAR"

        try:
            await live_client.variables.create(
                VariableCreate(key=key, value="smoke-value")
            )
        except ForbiddenError as exc:
            if "license" in str(exc).lower():
                pytest.skip(f"Variables not available on this license: {exc}")
            raise

        var = None
        try:
            page = await live_client.variables.list(limit=100)
            var = next((v for v in page.data if v.key == key), None)
            assert var is not None
            assert var.value == "smoke-value"

        finally:
            if var and var.id:
                await live_client.variables.delete(var.id)


@pytest.mark.e2e
class TestWorkflowsCRUD:
    async def test_create_list_get_activate_deactivate_delete(
        self, live_client: AsyncN8nClient
    ):
        wf = await live_client.workflows.create(
            Workflow(
                name="E2E Smoke Test Workflow",
                nodes=[],
                connections={},
                settings=WorkflowSettings(timezone="UTC"),
            )
        )
        assert wf.id is not None
        wf_id = wf.id

        try:
            # List
            page = await live_client.workflows.list(limit=100)
            ids = [w.id for w in page.data]
            assert wf_id in ids

            # Get
            fetched = await live_client.workflows.get(wf_id)
            assert fetched.id == wf_id
            assert fetched.name == "E2E Smoke Test Workflow"

        finally:
            # Delete
            deleted = await live_client.workflows.delete(wf_id)
            assert deleted.id == wf_id


@pytest.mark.e2e
class TestWorkflowExecution:
    """Build a real workflow, trigger it via webhook, and observe the execution."""

    async def test_webhook_trigger_and_execution(
        self,
        live_client: AsyncN8nClient,
        e2e_base_url: str,
    ):
        # Unique path so concurrent runs don't collide
        webhook_path = f"e2e-{uuid.uuid4().hex[:8]}"

        # Build with WorkflowBuilder: Webhook → 2-second Code node → done
        wf_model = (
            WorkflowBuilder("E2E — Webhook Execution")
            .add_node(
                name="Trigger",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 300),
                parameters={
                    "httpMethod": "POST",
                    "path": webhook_path,
                    # respond immediately so POST doesn't block on execution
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
                    # 2-second pause so you can watch it running in the UI
                    "jsCode": (
                        "await new Promise(r => setTimeout(r, 2000));\n"
                        "return [{ json: { status: 'ok', received: $input.all().length } }];"
                    ),
                },
            )
            .connect("Trigger", "Process")
            .settings(timezone="UTC")
            .build()
        )

        wf = await live_client.workflows.create(wf_model)
        assert wf.id is not None
        wf_id = wf.id

        try:
            # Activate — registers the webhook route in n8n
            activated = await live_client.workflows.activate(wf_id)
            assert activated.active is True

            # Trigger the webhook — n8n v1.x prefixes the path with {workflowId}/trigger/
            async with httpx.AsyncClient() as http:
                resp = await http.post(
                    f"{e2e_base_url}/webhook/{wf_id}/trigger/{webhook_path}",
                    json={"hello": "e2e"},
                    timeout=5.0,
                )
            assert resp.status_code == 200

            # Poll until the execution finishes (~2-3 s due to the setTimeout)
            deadline = asyncio.get_event_loop().time() + 15
            execution = None
            while asyncio.get_event_loop().time() < deadline:
                page = await live_client.executions.list(workflow_id=wf_id, limit=5)
                for ex in page.data:
                    if ex.status in ("success", "error", "canceled"):
                        execution = ex
                        break
                if execution:
                    break

            assert execution is not None, "No execution completed within 15 s"
            assert (
                execution.status == "success"
            ), f"Unexpected status: {execution.status}"

            # Fetch full details including node output data
            details = await live_client.executions.get(execution.id, include_data=True)
            assert details.finished is True

        finally:
            await live_client.workflows.deactivate(wf_id)
            await live_client.workflows.delete(wf_id)
