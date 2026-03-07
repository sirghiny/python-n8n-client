from __future__ import annotations

from n8n.models._base import N8nModel
from n8n.models.projects import Project


class Variable(N8nModel):
    id: str | None = None
    key: str
    value: str
    type: str | None = None
    project: Project | None = None


class VariableCreate(N8nModel):
    id: str | None = None
    key: str
    value: str
    type: str | None = None
    project_id: str | None = None
