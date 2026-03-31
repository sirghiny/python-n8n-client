from __future__ import annotations

from enum import Enum
from typing import Any

from n8n.models._base import N8nModel
from n8n.models.tags import Tag


class SaveDataExecution(str, Enum):
    all = "all"
    none = "none"


class CallerPolicy(str, Enum):
    any = "any"
    none = "none"
    workflows_from_a_list = "workflowsFromAList"
    workflows_from_same_owner = "workflowsFromSameOwner"


class Node(N8nModel):
    id: str | None = None
    name: str
    webhook_id: str | None = None
    disabled: bool | None = None
    notes_in_flow: bool | None = None
    notes: str | None = None
    type: str
    type_version: float
    execute_once: bool | None = None
    always_output_data: bool | None = None
    retry_on_fail: bool | None = None
    max_tries: int | None = None
    wait_between_tries: int | None = None
    continue_on_fail: bool | None = None
    on_error: str | None = None
    position: list[float]
    parameters: dict[str, Any] = {}
    credentials: dict[str, Any] | None = None
    created_at: str | None = None
    updated_at: str | None = None


class WorkflowSettings(N8nModel):
    save_execution_progress: bool | None = None
    save_manual_executions: bool | None = None
    save_data_error_execution: SaveDataExecution | None = None
    save_data_success_execution: SaveDataExecution | None = None
    execution_timeout: int | None = None
    error_workflow: str | None = None
    timezone: str | None = None
    execution_order: str | None = None
    caller_policy: CallerPolicy | None = None
    caller_ids: str | None = None
    time_saved_per_execution: float | None = None
    available_in_mcp: bool | None = None


class SharedWorkflowProject(N8nModel):
    id: str | None = None
    name: str | None = None
    type: str | None = None


class SharedWorkflow(N8nModel):
    role: str | None = None
    workflow_id: str | None = None
    project_id: str | None = None
    project: SharedWorkflowProject | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ActiveVersion(N8nModel):
    version_id: str | None = None
    workflow_id: str | None = None
    nodes: list[Node] | None = None
    connections: dict[str, Any] | None = None
    authors: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class WorkflowMeta(N8nModel):
    onboarding_id: str | None = None
    template_id: str | None = None
    instance_id: str | None = None
    template_creds_setup_completed: bool | None = None


class Workflow(N8nModel):
    id: str | None = None
    name: str
    active: bool | None = None
    created_at: str | None = None
    updated_at: str | None = None
    is_archived: bool | None = None
    version_id: str | None = None
    trigger_count: int | None = None
    nodes: list[Node] = []
    connections: dict[str, Any] = {}
    settings: WorkflowSettings = WorkflowSettings()
    static_data: Any | None = None
    pin_data: dict[str, Any] | None = None
    meta: WorkflowMeta | None = None
    tags: list[Tag] | None = None
    shared: list[SharedWorkflow] | None = None
    active_version: ActiveVersion | None = None


class WorkflowVersion(N8nModel):
    version_id: str
    workflow_id: str
    nodes: list[Node]
    connections: dict[str, Any]
    authors: str
    name: str | None = None
    description: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
