from __future__ import annotations

from typing import Any

from n8n.models._base import N8nModel


class AuditOptions(N8nModel):
    additional_options: dict[str, Any] | None = None


class AuditReport(N8nModel):
    """Audit report — keys are risk category names, values are risk report objects."""

    model_config = {  # type: ignore[assignment]
        "populate_by_name": True,
        "from_attributes": True,
        "extra": "allow",
    }
