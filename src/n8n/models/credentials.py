from __future__ import annotations

from typing import Any

from n8n.models._base import N8nModel


class CredentialSharedItem(N8nModel):
    id: str
    name: str
    role: str
    created_at: str
    updated_at: str


class CredentialResponse(N8nModel):
    id: str
    name: str
    type: str
    created_at: str
    updated_at: str


class CredentialListItem(CredentialResponse):
    shared: list[CredentialSharedItem] = []


class Credential(N8nModel):
    id: str | None = None
    name: str
    type: str
    data: dict[str, Any] | None = None
    is_resolvable: bool | None = None
    created_at: str | None = None
    updated_at: str | None = None


CredentialCreate = Credential  # Alias for create — same shape as Credential


class CredentialUpdate(N8nModel):
    name: str | None = None
    type: str | None = None
    data: dict[str, Any] | None = None
    is_global: bool | None = None
    is_resolvable: bool | None = None
    is_partial_data: bool | None = None
