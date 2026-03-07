from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from n8n.models._base import N8nModel


class ExecutionStatus(str, Enum):
    canceled = "canceled"
    crashed = "crashed"
    error = "error"
    new = "new"
    running = "running"
    success = "success"
    unknown = "unknown"
    waiting = "waiting"


class ExecutionMode(str, Enum):
    cli = "cli"
    error = "error"
    integrated = "integrated"
    internal = "internal"
    manual = "manual"
    retry = "retry"
    trigger = "trigger"
    webhook = "webhook"
    evaluation = "evaluation"
    chat = "chat"


class StopManyStatus(str, Enum):
    queued = "queued"
    running = "running"
    waiting = "waiting"


class Execution(N8nModel):
    id: str | int | None = None
    data: dict[str, Any] | None = None
    finished: bool | None = None
    mode: ExecutionMode | None = None
    retry_of: str | int | None = None
    retry_success_id: str | int | None = None
    started_at: datetime | None = None
    stopped_at: datetime | None = None
    workflow_id: str | int | None = None
    wait_till: datetime | None = None
    custom_data: dict[str, Any] | None = None
    status: ExecutionStatus | None = None


class StopManyRequest(N8nModel):
    status: list[StopManyStatus]
    workflow_id: str | None = None
    started_after: datetime | None = None
    started_before: datetime | None = None
