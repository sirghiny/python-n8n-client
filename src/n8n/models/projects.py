from __future__ import annotations

from datetime import datetime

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
    created_at: datetime | None = None
    updated_at: datetime | None = None
    role: str | None = None


class ProjectUserRelation(N8nModel):
    user_id: str
    role: str
