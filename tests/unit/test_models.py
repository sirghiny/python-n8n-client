"""Round-trip serialisation, camelCase aliasing, extra fields, enum validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from n8n.models import Tag, VariableCreate, Workflow, WorkflowSettings
from n8n.models.workflows import Node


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
