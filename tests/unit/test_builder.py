"""WorkflowBuilder: node assembly, connection compilation, validation."""

from __future__ import annotations

import warnings

import pytest

from n8n.builder import WorkflowBuilder, WorkflowBuildError
from n8n.models.workflows import Workflow


def _make_builder(name: str = "Test WF") -> WorkflowBuilder:
    return WorkflowBuilder(name)


def _add_webhook(b: WorkflowBuilder, node_name: str = "Webhook") -> WorkflowBuilder:
    return b.add_node(
        name=node_name,
        type="n8n-nodes-base.webhook",
        type_version=2,
        position=(0, 0),
        parameters={"path": "test"},
    )


def _add_set(b: WorkflowBuilder, node_name: str = "Set") -> WorkflowBuilder:
    return b.add_node(
        name=node_name,
        type="n8n-nodes-base.set",
        type_version=3,
        position=(200, 0),
        parameters={},
    )


class TestBuildBasic:
    def test_returns_workflow_model(self):
        b = _add_webhook(_make_builder())
        wf = b.build()
        assert isinstance(wf, Workflow)
        assert wf.name == "Test WF"

    def test_single_node_no_connections(self):
        b = _add_webhook(_make_builder())
        wf = b.build()
        assert len(wf.nodes) == 1
        assert wf.connections == {}

    def test_linear_chain(self):
        b = (
            _make_builder()
            .add_node(
                name="A",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 0),
                parameters={},
            )
            .add_node(
                name="B",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(200, 0),
                parameters={},
            )
            .add_node(
                name="C",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(400, 0),
                parameters={},
            )
            .connect("A", "B")
            .connect("B", "C")
        )
        wf = b.build()
        assert wf.connections["A"]["main"][0] == [
            {"node": "B", "type": "main", "index": 0}
        ]
        assert wf.connections["B"]["main"][0] == [
            {"node": "C", "type": "main", "index": 0}
        ]

    def test_fan_out(self):
        b = (
            _make_builder()
            .add_node(
                name="Trigger",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 0),
                parameters={},
            )
            .add_node(
                name="SlackNode",
                type="n8n-nodes-base.slack",
                type_version=2,
                position=(200, -80),
                parameters={},
            )
            .add_node(
                name="HTTP",
                type="n8n-nodes-base.httpRequest",
                type_version=4,
                position=(200, 80),
                parameters={},
            )
            .connect("Trigger", "SlackNode")
            .connect("Trigger", "HTTP")
        )
        wf = b.build()
        output_0 = wf.connections["Trigger"]["main"][0]
        targets = {conn["node"] for conn in output_0}
        assert targets == {"SlackNode", "HTTP"}

    def test_branch_outputs(self):
        b = (
            _make_builder()
            .add_node(
                name="If",
                type="n8n-nodes-base.if",
                type_version=2,
                position=(0, 0),
                parameters={},
            )
            .add_node(
                name="True Branch",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(200, -80),
                parameters={},
            )
            .add_node(
                name="False Branch",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(200, 80),
                parameters={},
            )
            .connect("If", "True Branch", source_output=0)
            .connect("If", "False Branch", source_output=1)
        )
        wf = b.build()
        assert wf.connections["If"]["main"][0][0]["node"] == "True Branch"
        assert wf.connections["If"]["main"][1][0]["node"] == "False Branch"


class TestValidation:
    def test_empty_builder_raises(self):
        with pytest.raises(WorkflowBuildError, match="at least one node"):
            _make_builder().build()

    def test_duplicate_node_name_raises_on_add(self):
        with pytest.raises(WorkflowBuildError, match="Duplicate node name"):
            (
                _make_builder()
                .add_node(
                    name="A",
                    type="n8n-nodes-base.webhook",
                    type_version=2,
                    position=(0, 0),
                    parameters={},
                )
                .add_node(
                    name="A",
                    type="n8n-nodes-base.set",
                    type_version=3,
                    position=(200, 0),
                    parameters={},
                )
            )

    def test_unknown_target_raises(self):
        b = _add_webhook(_make_builder()).connect("Webhook", "Missing")
        with pytest.raises(WorkflowBuildError, match="unknown target node"):
            b.build()

    def test_unknown_source_raises(self):
        b = _add_webhook(_make_builder())
        b._edges.append(("Ghost", "Webhook", 0))
        with pytest.raises(WorkflowBuildError, match="unknown source node"):
            b.build()

    def test_orphan_node_warns(self):
        b = (
            _make_builder()
            .add_node(
                name="A",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 0),
                parameters={},
            )
            .add_node(
                name="Orphan",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(200, 0),
                parameters={},
            )
        )
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            b.build()
        assert any("Orphan" in str(warning.message) for warning in w)

    def test_multiple_errors_collected(self):
        """Validate collects all errors in a single exception."""
        b = _add_webhook(_make_builder())
        b._edges.append(("Ghost1", "Ghost2", 0))
        with pytest.raises(WorkflowBuildError) as exc_info:
            b.build()
        msg = str(exc_info.value)
        assert "Ghost1" in msg
        assert "Ghost2" in msg


class TestSettings:
    def test_settings_applied(self):
        b = _add_webhook(_make_builder()).settings(timezone="UTC")
        wf = b.build()
        assert wf.settings.timezone == "UTC"

    def test_default_empty_settings(self):
        b = _add_webhook(_make_builder())
        wf = b.build()
        assert wf.settings is not None

    def test_settings_merge(self):
        """Multiple settings() calls should merge, not replace."""
        b = (
            _add_webhook(_make_builder())
            .settings(timezone="UTC")
            .settings(execution_timeout=300)
        )
        wf = b.build()
        assert wf.settings.timezone == "UTC"
        assert wf.settings.execution_timeout == 300


class TestAutoPosition:
    def test_auto_position_assigns_coordinates(self):
        b = (
            _make_builder()
            .add_node(
                name="A",
                type="n8n-nodes-base.webhook",
                type_version=2,
                position=(0, 0),
                parameters={},
            )
            .add_node(
                name="B",
                type="n8n-nodes-base.set",
                type_version=3,
                position=(0, 0),
                parameters={},
            )
            .connect("A", "B")
        )
        wf = b.build(auto_position=True)
        nodes_by_name = {n.name: n for n in wf.nodes}
        # A should be at x=0 (level 0), B at x=200 (level 1)
        assert nodes_by_name["A"].position[0] == 0
        assert nodes_by_name["B"].position[0] == 200
