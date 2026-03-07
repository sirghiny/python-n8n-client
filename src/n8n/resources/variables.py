from __future__ import annotations

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.variables import Variable, VariableCreate
from n8n.resources._base import BaseResource


class VariablesResource(BaseResource):
    async def list(
        self,
        *,
        project_id: str | None = None,
        state: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Variable]:
        params = {
            "projectId": project_id,
            "state": state,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/variables", params=params)
        return PaginatedList[Variable].model_validate(resp.json())

    async def create(self, body: VariableCreate) -> None:
        await self._http.request(
            "POST", "/variables", json=body.model_dump(by_alias=True, exclude_none=True)
        )

    async def update(self, id: str, body: VariableCreate) -> None:
        await self._http.request(
            "PUT",
            f"/variables/{id}",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )

    async def delete(self, id: str) -> None:
        await self._http.request("DELETE", f"/variables/{id}")

    def list_all(self, **params: object) -> AsyncPaginator[Variable]:
        return self._list_all(self.list, **params)
