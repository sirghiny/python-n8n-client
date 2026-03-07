from __future__ import annotations

from enum import Enum
from typing import Any

from n8n.models._base import N8nModel


class PullAutoPublish(str, Enum):
    none = "none"
    all = "all"
    published = "published"


class PullRequest(N8nModel):
    force: bool | None = None
    auto_publish: PullAutoPublish | None = None
    variables: dict[str, Any] | None = None


class ImportResult(N8nModel):
    """Result of a source-control pull import operation."""

    variables: dict[str, list[str]] | None = None
    credentials: list[dict[str, Any]] | None = None
    workflows: list[dict[str, Any]] | None = None
    tags: dict[str, Any] | None = None
