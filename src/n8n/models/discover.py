from __future__ import annotations

from typing import Any

from n8n.models._base import N8nModel


class DiscoverEndpoint(N8nModel):
    method: str | None = None
    path: str | None = None
    operation_id: str | None = None
    request_schema: dict[str, Any] | None = None


class DiscoverResourceInfo(N8nModel):
    operations: list[str] | None = None
    endpoints: list[DiscoverEndpoint] | None = None


class DiscoverFilter(N8nModel):
    description: str | None = None
    values: list[str] | None = None


class DiscoverData(N8nModel):
    scopes: list[str] | None = None
    resources: dict[str, DiscoverResourceInfo] | None = None
    filters: dict[str, DiscoverFilter] | None = None
    spec_url: str | None = None


class DiscoverResponse(N8nModel):
    data: DiscoverData | None = None
