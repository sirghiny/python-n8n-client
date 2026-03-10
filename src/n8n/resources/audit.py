from __future__ import annotations

from typing import Any

from n8n.models.audit import AuditOptions, AuditReport
from n8n.resources._base import BaseResource


class AuditResource(BaseResource):
    """Operations on /audit."""

    async def generate(self, body: AuditOptions | None = None) -> AuditReport:
        """Generate a security audit report."""
        json_body: dict[str, Any] | None = None
        if body is not None:
            json_body = body.model_dump(by_alias=True, exclude_unset=True)
        resp = await self._http.request("POST", "/audit", json=json_body)
        return AuditReport.model_validate(resp.json())
