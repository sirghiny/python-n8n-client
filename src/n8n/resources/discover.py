from __future__ import annotations

from n8n.models.discover import DiscoverResponse
from n8n.resources._base import BaseResource


class DiscoverResource(BaseResource):
    """Operations on /discover."""

    async def get(
        self,
        *,
        include: str | None = None,
        resource: str | None = None,
        operation: str | None = None,
    ) -> DiscoverResponse:
        """Discover available API capabilities for the authenticated key."""
        params = {
            "include": include,
            "resource": resource,
            "operation": operation,
        }
        resp = await self._http.request("GET", "/discover", params=params)
        return DiscoverResponse.model_validate(resp.json())
