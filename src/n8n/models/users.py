from __future__ import annotations

from datetime import datetime

from n8n.models._base import N8nModel


class User(N8nModel):
    id: str | None = None
    email: str
    first_name: str | None = None
    last_name: str | None = None
    is_pending: bool | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    role: str | None = None


class UserCreate(N8nModel):
    email: str
    role: str | None = None
