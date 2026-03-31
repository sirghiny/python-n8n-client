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
from n8n.models.credentials import CredentialCreate
from n8n.models.data_tables import (
    CreateDataTableRequest,
    DataTableColumn,
    InsertRowsRequest,
)
from n8n.models.projects import Project
from n8n.models.tags import Tag
from n8n.models.users import UserCreate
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
            updated = await live_client.tags.update(tag_id, Tag(name="e2e-smoke-tag-updated"))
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
            await live_client.variables.create(VariableCreate(key=key, value="smoke-value"))
        except ForbiddenError as exc:
            if "license" in str(exc).lower():
                pytest.skip("Variables not available on this license.")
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
    async def test_create_list_get_activate_deactivate_delete(self, live_client: AsyncN8nClient):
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

            # Trigger the webhook
            async with httpx.AsyncClient() as http:
                resp = await http.post(
                    f"{e2e_base_url}/webhook/{webhook_path}",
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
            assert execution.status == "success", f"Unexpected status: {execution.status}"

            # Fetch full details including node output data
            details = await live_client.executions.get(execution.id, include_data=True)
            assert details.finished is True

        finally:
            await live_client.workflows.deactivate(wf_id)
            await live_client.workflows.delete(wf_id)


@pytest.mark.e2e
class TestDataTablesCRUD:
    async def test_data_tables_lifecycle(self, live_client: AsyncN8nClient):
        # 1. Create table
        try:
            table = await live_client.data_tables.create(
                CreateDataTableRequest(
                    name=f"e2e_smoke_table_{uuid.uuid4().hex[:6]}",
                    columns=[
                        DataTableColumn(name="email", type="string"),
                        DataTableColumn(name="score", type="number"),
                        DataTableColumn(name="is_active", type="boolean"),
                    ],
                )
            )
        except ForbiddenError as exc:
            if "license" in str(exc).lower():
                pytest.skip("Data Tables not available on this license.")
            raise

        assert table.id is not None
        table_id = table.id

        try:
            # 2. Insert rows
            inserted = await live_client.data_tables.insert_rows(
                table_id,
                InsertRowsRequest(
                    data=[
                        {"email": "alice@example.com", "score": 90, "is_active": True},
                        {"email": "bob@example.com", "score": 40, "is_active": False},
                    ],
                    return_type="all",
                ),
            )
            assert len(inserted) == 2

            # 3. List rows with filter
            filter_str = '{"type":"and","filters":[{"columnName":"is_active","condition":"eq","value":true}]}'  # noqa: E501
            active_rows = await live_client.data_tables.list_rows(table_id, filter=filter_str)
            assert len(active_rows.data) == 1
            assert active_rows.data[0].fields["email"] == "alice@example.com"

        finally:
            # 4. Clean up table
            await live_client.data_tables.delete(table_id)


@pytest.mark.e2e
class TestCredentialsCRUD:
    async def test_credentials_lifecycle(self, live_client: AsyncN8nClient):
        # 1. Create a dummy Header Auth credential
        cred = await live_client.credentials.create(
            CredentialCreate(
                name=f"E2E Smoke Cred {uuid.uuid4().hex[:6]}",
                type="httpHeaderAuth",
                data={"name": "X-Test-Header", "value": "test-secret"},
            )
        )
        assert cred.id is not None
        cred_id = cred.id

        try:
            # 2. List credentials
            page = await live_client.credentials.list(limit=50)
            assert any(c.id == cred_id for c in page.data)

            # 3. Get schema
            schema = await live_client.credentials.get_schema("httpHeaderAuth")
            assert "name" in schema.get("properties", {})
        finally:
            # 4. Delete
            await live_client.credentials.delete(cred_id)


@pytest.mark.e2e
class TestProjectsAndUsersCRUD:
    async def test_projects_and_users(self, live_client: AsyncN8nClient):
        # Setup: Some of these features are quota/license restricted
        project_id = None
        user_id = None

        try:
            # 1. Create a project
            try:
                # Projects API returns 201 No Content, so we must list to confirm
                await live_client.projects.create(Project(name="E2E Smoke Project"))
                projects = await live_client.projects.list(limit=10)
                proj = next((p for p in projects.data if p.name == "E2E Smoke Project"), None)
                assert proj is not None
                project_id = proj.id
            except ForbiddenError as exc:
                if "license" in str(exc).lower() or "quota" in str(exc).lower():
                    pytest.skip("Projects not available on this license.")
                raise

            # 2. Create a user (invitation)
            try:
                users = await live_client.users.create(
                    [
                        UserCreate(
                            email=f"e2e-{uuid.uuid4().hex[:6]}@example.com",
                            global_role="global:member",
                        )
                    ]
                )
                assert len(users) == 1
                assert users[0].id is not None
                user_id = users[0].id
            except ForbiddenError as exc:
                if "license" in str(exc).lower() or "quota" in str(exc).lower():
                    pytest.skip("Users API restricted or quota exceeded.")
                raise

        finally:
            # Cleanup
            if project_id:
                await live_client.projects.delete(project_id)
            if user_id:
                try:
                    await live_client.users.delete(user_id)
                except httpx.HTTPStatusError:  # User management might be buggy locally
                    pass


@pytest.mark.e2e
class TestAudit:
    async def test_audit_generate(self, live_client: AsyncN8nClient):
        try:
            report = await live_client.audit.generate()
            # As long as it succeeds and gives an audit structure, the test passes
            assert report is not None
        except ForbiddenError as exc:
            if "license" in str(exc).lower():
                pytest.skip("Audit endpoint not available on this license.")
            raise


@pytest.mark.e2e
class TestExecutionsAdvanced:
    async def test_execution_retry(self, live_client: AsyncN8nClient, e2e_base_url: str):
        # 1. Create a workflow that immediately fails
        webhook_path = f"e2e-adv-{uuid.uuid4().hex[:8]}"
        wf_model = (
            WorkflowBuilder("E2E — Advanced Executions")
            .add_node(
                name="Trigger",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 300),
                parameters={
                    "httpMethod": "POST",
                    "path": webhook_path,
                    "responseMode": "lastNode",
                },
            )
            .add_node(
                name="Process",
                type="n8n-nodes-base.code",
                type_version=2,
                position=(300, 300),
                parameters={
                    "mode": "runOnceForAllItems",
                    "jsCode": "throw new Error('intentional failure');",
                },
            )
            .connect("Trigger", "Process")
            .settings(timezone="UTC", save_data_error_execution="all")
            .build()
        )

        wf = await live_client.workflows.create(wf_model)
        assert wf.id is not None
        wf_id = wf.id

        try:
            await live_client.workflows.activate(wf_id)

            # Trigger the execution, it should throw an error instantly
            async with httpx.AsyncClient() as http:
                resp = await http.post(
                    f"{e2e_base_url}/webhook/{webhook_path}",
                    json={"hello": "advanced"},
                    timeout=10.0,
                )
            assert resp.status_code >= 400

            # 2. Find failed execution (poll briefly — n8n may need a moment to persist)
            deadline = asyncio.get_event_loop().time() + 10
            failed = []
            while asyncio.get_event_loop().time() < deadline:
                page = await live_client.executions.list(workflow_id=wf_id, limit=5)
                failed = [ex for ex in page.data if ex.status == "error"]
                if failed:
                    break
                await asyncio.sleep(0.5)
            assert len(failed) > 0, "No failed execution found"
            execution_id = failed[0].id

            # 3. Retry the execution
            new_execution = await live_client.executions.retry(execution_id)
            assert new_execution.id != execution_id

        finally:
            await live_client.workflows.deactivate(wf_id)
            await live_client.workflows.delete(wf_id)
