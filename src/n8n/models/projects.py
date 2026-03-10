from __future__ import annotations

from n8n.models._base import N8nModel


class Project(N8nModel):
    id: str | None = None
    name: str
    type: str | None = None


class ProjectMember(N8nModel):
    id: str | None = None
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    role: str | None = None


class ProjectUserRelation(N8nModel):
    user_id: str
    role: str
