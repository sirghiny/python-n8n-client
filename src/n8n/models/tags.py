from __future__ import annotations

from n8n.models._base import N8nModel


class Tag(N8nModel):
    id: str | None = None
    name: str
    created_at: str | None = None
    updated_at: str | None = None


class TagId(N8nModel):
    id: str
