from __future__ import annotations

import builtins
from typing import Any

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.executions import (
    Execution,
    ExecutionStatus,
    StopManyRequest,
)
from n8n.models.tags import Tag
from n8n.resources._base import BaseResource


class ExecutionsResource(BaseResource):
    """Operations on /executions."""

    async def list(
        self,
        *,
        status: ExecutionStatus | str | None = None,
        workflow_id: str | None = None,
        project_id: str | None = None,
        include_data: bool | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Execution]:
        """List executions with optional filtering and pagination."""
        params = {
            "status": (status.value if isinstance(status, ExecutionStatus) else status),
            "workflowId": workflow_id,
            "projectId": project_id,
            "includeData": include_data,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/executions", params=params)
        return PaginatedList[Execution].model_validate(resp.json())

    async def get(self, id: int, *, include_data: bool | None = None) -> Execution:
        """Get an execution by ID."""
        params = {"includeData": include_data}
        resp = await self._http.request("GET", f"/executions/{id}", params=params)
        return Execution.model_validate(resp.json())

    async def delete(self, id: int) -> Execution:
        """Delete an execution by ID."""
        resp = await self._http.request("DELETE", f"/executions/{id}")
        return Execution.model_validate(resp.json())

    async def retry(self, id: int, *, load_workflow: bool | None = None) -> Execution:
        """Retry a failed execution."""
        body: dict[str, Any] | None = None
        if load_workflow is not None:
            body = {"loadWorkflow": load_workflow}
        resp = await self._http.request("POST", f"/executions/{id}/retry", json=body)
        return Execution.model_validate(resp.json())

    async def stop(self, id: int) -> Execution:
        """Stop a running execution."""
        resp = await self._http.request("POST", f"/executions/{id}/stop")
        return Execution.model_validate(resp.json())

    async def stop_many(self, body: StopManyRequest) -> dict[str, Any]:
        """Bulk-stop executions matching the given criteria."""
        resp = await self._http.request(
            "POST",
            "/executions/stop",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        result: dict[str, Any] = resp.json()
        return result

    async def get_tags(self, id: int) -> builtins.list[Tag]:
        """Get tags for an execution."""
        resp = await self._http.request("GET", f"/executions/{id}/tags")
        return [Tag.model_validate(t) for t in resp.json()]

    async def update_tags(
        self, id: int, tag_ids: builtins.list[str]
    ) -> builtins.list[Tag]:
        """Replace tags on an execution."""
        body = [{"id": tid} for tid in tag_ids]
        resp = await self._http.request("PUT", f"/executions/{id}/tags", json=body)
        return [Tag.model_validate(t) for t in resp.json()]

    def list_all(self, **params: object) -> AsyncPaginator[Execution]:
        """Auto-paginating iterator over all executions."""
        return self._list_all(self.list, **params)
