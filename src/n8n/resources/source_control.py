from __future__ import annotations

from n8n.models.source_control import ImportResult, PullRequest
from n8n.resources._base import BaseResource


class SourceControlResource(BaseResource):
    async def pull(self, body: PullRequest) -> ImportResult:
        resp = await self._http.request(
            "POST",
            "/source-control/pull",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return ImportResult.model_validate(resp.json())
