from __future__ import annotations

from datetime import datetime
from typing import Any

from n8n.models._base import N8nModel


class CredentialSharedItem(N8nModel):
    id: str
    name: str
    role: str
    created_at: datetime
    updated_at: datetime


class CredentialResponse(N8nModel):
    id: str
    name: str
    type: str
    created_at: datetime
    updated_at: datetime


class CredentialListItem(CredentialResponse):
    shared: list[CredentialSharedItem] = []


class Credential(N8nModel):
    id: str | None = None
    name: str
    type: str
    data: dict[str, Any]
    is_resolvable: bool | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


# Alias for create — same shape as Credential
CredentialCreate = Credential


class CredentialUpdate(N8nModel):
    name: str | None = None
    type: str | None = None
    data: dict[str, Any] | None = None
    is_global: bool | None = None
    is_resolvable: bool | None = None
    is_partial_data: bool | None = None
