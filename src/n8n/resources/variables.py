from __future__ import annotations

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.variables import Variable, VariableCreate
from n8n.resources._base import BaseResource


class VariablesResource(BaseResource):
    """Operations on /variables."""

    async def list(
        self,
        *,
        project_id: str | None = None,
        state: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Variable]:
        """List variables with optional filtering and pagination."""
        params = {
            "projectId": project_id,
            "state": state,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/variables", params=params)
        return PaginatedList[Variable].model_validate(resp.json())

    async def create(self, body: VariableCreate) -> None:
        """Create a new variable. Returns None (201 no body)."""
        await self._http.request(
            "POST",
            "/variables",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )

    async def update(self, id: str, body: VariableCreate) -> None:
        """Update a variable by ID. Returns None (204 no body)."""
        await self._http.request(
            "PUT",
            f"/variables/{id}",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )

    async def delete(self, id: str) -> None:
        """Delete a variable by ID. Returns None (204 no body)."""
        await self._http.request("DELETE", f"/variables/{id}")

    def list_all(self, **params: object) -> AsyncPaginator[Variable]:
        """Auto-paginating iterator over all variables."""
        return self._list_all(self.list, **params)
