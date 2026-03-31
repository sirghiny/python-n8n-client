"""Round-trip serialisation, camelCase aliasing, extra fields, enum validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from n8n.models import Tag, VariableCreate, Workflow, WorkflowSettings
from n8n.models.credentials import Credential, CredentialUpdate
from n8n.models.data_tables import ColumnType, DataTable, DataTableColumn
from n8n.models.discover import DiscoverEndpoint, DiscoverResponse
from n8n.models.executions import Execution, ExecutionMode, ExecutionStatus
from n8n.models.projects import Project
from n8n.models.source_control import ImportResult, PullRequest
from n8n.models.users import User, UserCreate
from n8n.models.workflows import Node, WorkflowMeta


class TestTagModel:
    def test_round_trip_camel(self):
        data = {
            "id": "abc",
            "name": "prod",
            "createdAt": "2024-01-01T00:00:00Z",
            "updatedAt": "2024-01-01T00:00:00Z",
        }
        tag = Tag.model_validate(data)
        dumped = tag.model_dump(by_alias=True, exclude_none=True)
        assert dumped["name"] == "prod"
        assert dumped["id"] == "abc"
        assert "createdAt" in dumped

    def test_snake_case_accepted(self):
        tag = Tag.model_validate({"name": "prod", "created_at": "2024-01-01T00:00:00Z"})
        assert tag.name == "prod"

    def test_name_required(self):
        with pytest.raises(ValidationError):
            Tag.model_validate({})

    def test_extra_fields_allowed(self):
        tag = Tag.model_validate({"name": "test", "someNewField": "value"})
        assert tag.model_extra["someNewField"] == "value"


class TestVariableModel:
    def test_round_trip(self):
        v = VariableCreate(key="HOST", value="localhost")
        dumped = v.model_dump(by_alias=True, exclude_none=True)
        assert dumped["key"] == "HOST"
        assert dumped["value"] == "localhost"

    def test_project_id_camel(self):
        v = VariableCreate(key="K", value="V", project_id="pid123")
        dumped = v.model_dump(by_alias=True, exclude_none=True)
        assert "projectId" in dumped
        assert dumped["projectId"] == "pid123"


class TestWorkflowModel:
    def test_defaults(self):
        wf = Workflow(name="My WF")
        assert wf.nodes == []
        assert wf.connections == {}

    def test_settings_nested(self):
        wf = Workflow(
            name="WF",
            settings=WorkflowSettings(timezone="UTC"),
        )
        assert wf.settings.timezone == "UTC"

    def test_round_trip_camel(self):
        data = {
            "id": "wf1",
            "name": "Wf",
            "active": False,
            "nodes": [],
            "connections": {},
            "settings": {"timezone": "UTC"},
        }
        wf = Workflow.model_validate(data)
        assert wf.id == "wf1"
        assert wf.settings.timezone == "UTC"

    def test_new_readonly_fields(self):
        data = {
            "id": "wf1",
            "name": "Wf",
            "isArchived": True,
            "versionId": "v42",
            "triggerCount": 3,
            "nodes": [],
            "connections": {},
        }
        wf = Workflow.model_validate(data)
        assert wf.is_archived is True
        assert wf.version_id == "v42"
        assert wf.trigger_count == 3
        dumped = wf.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["isArchived"] is True
        assert dumped["versionId"] == "v42"
        assert dumped["triggerCount"] == 3

    def test_pin_data_and_meta(self):
        data = {
            "name": "Wf",
            "pinData": {"Start": [{"json": {"key": "val"}}]},
            "meta": {
                "templateId": "t1",
                "instanceId": "i1",
                "templateCredsSetupCompleted": True,
            },
            "nodes": [],
            "connections": {},
        }
        wf = Workflow.model_validate(data)
        assert wf.pin_data == {"Start": [{"json": {"key": "val"}}]}
        assert wf.meta is not None
        assert wf.meta.template_id == "t1"
        assert wf.meta.template_creds_setup_completed is True

    def test_pin_data_nullable(self):
        wf = Workflow.model_validate({"name": "Wf", "pinData": None})
        assert wf.pin_data is None


class TestWorkflowMetaModel:
    def test_round_trip(self):
        meta = WorkflowMeta.model_validate(
            {"templateId": "t1", "onboardingId": "ob1", "instanceId": "i1"}
        )
        assert meta.template_id == "t1"
        dumped = meta.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["templateId"] == "t1"
        assert dumped["onboardingId"] == "ob1"

    def test_all_optional(self):
        meta = WorkflowMeta()
        dumped = meta.model_dump(by_alias=True, exclude_unset=True)
        assert dumped == {}


class TestDiscoverModel:
    def test_response_round_trip(self):
        data = {
            "data": {
                "scopes": ["workflow:read", "tag:read"],
                "resources": {
                    "workflow": {
                        "operations": ["read", "list"],
                        "endpoints": [
                            {"method": "GET", "path": "/workflows", "operationId": "getWorkflows"}
                        ],
                    }
                },
                "filters": {
                    "resource": {"description": "Filter by resource", "values": ["workflow"]}
                },
                "specUrl": "https://docs.n8n.io/api/v1/openapi.yml",
            }
        }
        resp = DiscoverResponse.model_validate(data)
        assert resp.data is not None
        assert resp.data.scopes == ["workflow:read", "tag:read"]
        assert "workflow" in resp.data.resources
        wf_resource = resp.data.resources["workflow"]
        assert wf_resource.operations == ["read", "list"]
        assert len(wf_resource.endpoints) == 1
        assert wf_resource.endpoints[0].method == "GET"
        assert resp.data.spec_url == "https://docs.n8n.io/api/v1/openapi.yml"

    def test_endpoint_request_schema(self):
        ep = DiscoverEndpoint.model_validate(
            {"method": "POST", "path": "/workflows", "requestSchema": {"type": "object"}}
        )
        assert ep.request_schema == {"type": "object"}

    def test_empty_data(self):
        resp = DiscoverResponse.model_validate({"data": {}})
        assert resp.data is not None
        assert resp.data.scopes is None


class TestNodeModel:
    def test_basic_node(self):
        node = Node(
            name="Test",
            type="n8n-nodes-base.webhook",
            type_version=2,
            position=[0, 0],
        )
        dumped = node.model_dump(by_alias=True, exclude_none=True)
        assert dumped["typeVersion"] == 2
        assert dumped["position"] == [0, 0]


class TestCredentialModel:
    def test_round_trip_camel(self):
        data = {
            "id": "c1",
            "name": "GitHub Token",
            "type": "githubApi",
            "createdAt": "2024-01-01T00:00:00Z",
            "updatedAt": "2024-01-01T00:00:00Z",
        }
        cred = Credential.model_validate(data)
        assert cred.id == "c1"
        assert cred.name == "GitHub Token"
        dumped = cred.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["createdAt"] == "2024-01-01T00:00:00Z"

    def test_name_and_type_required(self):
        with pytest.raises(ValidationError):
            Credential.model_validate({})

    def test_update_all_optional(self):
        update = CredentialUpdate()
        dumped = update.model_dump(by_alias=True, exclude_unset=True)
        assert dumped == {}

    def test_update_camel_aliases(self):
        update = CredentialUpdate(name="New", is_global=True, is_partial_data=False)
        dumped = update.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["isGlobal"] is True
        assert dumped["isPartialData"] is False


class TestExecutionModel:
    def test_round_trip_camel(self):
        data = {
            "id": 1001,
            "finished": True,
            "mode": "manual",
            "status": "success",
            "startedAt": "2024-01-01T00:00:00Z",
            "stoppedAt": "2024-01-01T00:00:01Z",
            "workflowId": 42,
        }
        ex = Execution.model_validate(data)
        assert ex.id == 1001
        assert ex.status == ExecutionStatus.success
        assert ex.mode == ExecutionMode.manual
        assert ex.workflow_id == 42
        dumped = ex.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["startedAt"] == "2024-01-01T00:00:00Z"
        assert dumped["workflowId"] == 42

    def test_status_enum_values(self):
        for status in ("canceled", "error", "running", "success", "waiting"):
            ex = Execution.model_validate({"status": status})
            assert ex.status == status

    def test_snake_case_accepted(self):
        ex = Execution.model_validate({"workflow_id": 5, "started_at": "2024-01-01T00:00:00Z"})
        assert ex.workflow_id == 5


class TestProjectModel:
    def test_round_trip(self):
        data = {"id": "p1", "name": "My Project", "type": "team"}
        proj = Project.model_validate(data)
        assert proj.id == "p1"
        assert proj.type == "team"
        dumped = proj.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["name"] == "My Project"

    def test_name_required(self):
        with pytest.raises(ValidationError):
            Project.model_validate({})


class TestUserModel:
    def test_round_trip_camel(self):
        data = {
            "id": "u1",
            "email": "alice@example.com",
            "firstName": "Alice",
            "lastName": "Smith",
            "isPending": False,
            "role": "global:member",
        }
        user = User.model_validate(data)
        assert user.first_name == "Alice"
        assert user.is_pending is False
        dumped = user.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["firstName"] == "Alice"
        assert dumped["isPending"] is False

    def test_create_minimal(self):
        uc = UserCreate(email="bob@example.com")
        dumped = uc.model_dump(by_alias=True, exclude_unset=True)
        assert dumped == {"email": "bob@example.com"}

    def test_create_with_role(self):
        uc = UserCreate(email="bob@example.com", role="global:admin")
        dumped = uc.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["role"] == "global:admin"


class TestDataTableModel:
    def test_round_trip_camel(self):
        data = {
            "id": "dt1",
            "name": "leads",
            "columns": [{"id": "col1", "name": "email", "type": "string", "index": 0}],
            "projectId": "p1",
            "createdAt": "2024-01-01T00:00:00Z",
            "updatedAt": "2024-01-01T00:00:00Z",
        }
        table = DataTable.model_validate(data)
        assert table.project_id == "p1"
        assert table.columns[0].name == "email"
        assert table.columns[0].type == ColumnType.string

    def test_column_type_enum(self):
        col = DataTableColumn(name="score", type=ColumnType.number)
        dumped = col.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["type"] == "number"


class TestPullRequestModel:
    def test_force_field(self):
        pr = PullRequest(force=True)
        dumped = pr.model_dump(by_alias=True, exclude_unset=True)
        assert dumped["force"] is True

    def test_import_result_round_trip(self):
        data = {
            "variables": {"SMTP_HOST": [], "DB_URL": []},
            "tags": {"prod": [], "dev": []},
            "workflows": [{"id": "wf1", "name": "My Workflow"}],
            "credentials": [{"id": "c1", "name": "GitHub"}],
        }
        result = ImportResult.model_validate(data)
        assert result.variables["SMTP_HOST"] == []
        assert len(result.workflows) == 1
        assert result.workflows[0]["name"] == "My Workflow"
