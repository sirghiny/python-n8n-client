from __future__ import annotations

import builtins
from typing import Any

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.tags import Tag
from n8n.models.workflows import Workflow, WorkflowVersion
from n8n.resources._base import BaseResource


class WorkflowsResource(BaseResource):
    """Operations on /workflows."""

    async def list(
        self,
        *,
        active: bool | None = None,
        tags: str | None = None,
        name: str | None = None,
        project_id: str | None = None,
        exclude_pinned_data: bool | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Workflow]:
        """List workflows with optional filtering and pagination."""
        params = {
            "active": active,
            "tags": tags,
            "name": name,
            "projectId": project_id,
            "excludePinnedData": exclude_pinned_data,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/workflows", params=params)
        return PaginatedList[Workflow].model_validate(resp.json())

    async def create(self, body: Workflow) -> Workflow:
        """Create a new workflow."""
        resp = await self._http.request(
            "POST",
            "/workflows",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return Workflow.model_validate(resp.json())

    async def get(
        self, id: str, *, exclude_pinned_data: bool | None = None
    ) -> Workflow:
        """Get a workflow by ID."""
        params = {"excludePinnedData": exclude_pinned_data}
        resp = await self._http.request("GET", f"/workflows/{id}", params=params)
        return Workflow.model_validate(resp.json())

    async def update(self, id: str, body: Workflow) -> Workflow:
        """Update a workflow by ID."""
        resp = await self._http.request(
            "PUT",
            f"/workflows/{id}",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return Workflow.model_validate(resp.json())

    async def delete(self, id: str) -> Workflow:
        """Delete a workflow by ID."""
        resp = await self._http.request("DELETE", f"/workflows/{id}")
        return Workflow.model_validate(resp.json())

    async def get_version(self, id: str, version_id: str) -> WorkflowVersion:
        """Get a specific version of a workflow."""
        resp = await self._http.request("GET", f"/workflows/{id}/{version_id}")
        return WorkflowVersion.model_validate(resp.json())

    async def activate(self, id: str, **opts: Any) -> Workflow:
        """Activate (publish) a workflow."""
        body = opts if opts else None
        resp = await self._http.request("POST", f"/workflows/{id}/activate", json=body)
        return Workflow.model_validate(resp.json())

    async def deactivate(self, id: str) -> Workflow:
        """Deactivate a workflow."""
        resp = await self._http.request("POST", f"/workflows/{id}/deactivate")
        return Workflow.model_validate(resp.json())

    async def transfer(self, id: str, destination_project_id: str) -> None:
        """Transfer a workflow to another project."""
        await self._http.request(
            "PUT",
            f"/workflows/{id}/transfer",
            json={"destinationProjectId": destination_project_id},
        )

    async def get_tags(self, id: str) -> builtins.list[Tag]:
        """Get tags for a workflow."""
        resp = await self._http.request("GET", f"/workflows/{id}/tags")
        return [Tag.model_validate(t) for t in resp.json()]

    async def update_tags(
        self, id: str, tag_ids: builtins.list[str]
    ) -> builtins.list[Tag]:
        """Replace tags on a workflow."""
        body = [{"id": tid} for tid in tag_ids]
        resp = await self._http.request("PUT", f"/workflows/{id}/tags", json=body)
        return [Tag.model_validate(t) for t in resp.json()]

    def list_all(self, **params: object) -> AsyncPaginator[Workflow]:
        """Auto-paginating iterator over all workflows."""
        return self._list_all(self.list, **params)
