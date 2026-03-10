from __future__ import annotations

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.tags import Tag
from n8n.resources._base import BaseResource


class TagsResource(BaseResource):
    """Operations on /tags."""

    async def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Tag]:
        """List tags with optional pagination."""
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", "/tags", params=params)
        return PaginatedList[Tag].model_validate(resp.json())

    async def create(self, body: Tag) -> Tag:
        """Create a new tag."""
        resp = await self._http.request(
            "POST",
            "/tags",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return Tag.model_validate(resp.json())

    async def get(self, id: str) -> Tag:
        """Get a tag by ID."""
        resp = await self._http.request("GET", f"/tags/{id}")
        return Tag.model_validate(resp.json())

    async def update(self, id: str, body: Tag) -> Tag:
        """Update a tag by ID."""
        resp = await self._http.request(
            "PUT",
            f"/tags/{id}",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return Tag.model_validate(resp.json())

    async def delete(self, id: str) -> Tag:
        """Delete a tag by ID."""
        resp = await self._http.request("DELETE", f"/tags/{id}")
        return Tag.model_validate(resp.json())

    def list_all(self, **params: object) -> AsyncPaginator[Tag]:
        """Auto-paginating iterator over all tags."""
        return self._list_all(self.list, **params)
