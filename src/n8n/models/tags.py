from __future__ import annotations

from datetime import datetime

from n8n.models._base import N8nModel


class Tag(N8nModel):
    id: str | None = None
    name: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TagId(N8nModel):
    id: str
