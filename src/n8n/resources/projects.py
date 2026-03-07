from __future__ import annotations

from typing import List

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.projects import Project, ProjectMember, ProjectUserRelation
from n8n.resources._base import BaseResource


class ProjectsResource(BaseResource):
    async def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Project]:
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", "/projects", params=params)
        return PaginatedList[Project].model_validate(resp.json())

    async def create(self, body: Project) -> Project:
        resp = await self._http.request(
            "POST", "/projects", json=body.model_dump(by_alias=True, exclude_none=True)
        )
        return Project.model_validate(resp.json())

    async def update(self, id: str, body: Project) -> None:
        await self._http.request(
            "PUT",
            f"/projects/{id}",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )

    async def delete(self, id: str) -> None:
        await self._http.request("DELETE", f"/projects/{id}")

    async def list_users(
        self,
        id: str,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[ProjectMember]:
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", f"/projects/{id}/users", params=params)
        return PaginatedList[ProjectMember].model_validate(resp.json())

    async def add_users(self, id: str, relations: List[ProjectUserRelation]) -> None:
        body = [r.model_dump(by_alias=True, exclude_none=True) for r in relations]
        await self._http.request("POST", f"/projects/{id}/users", json=body)

    async def remove_user(self, project_id: str, user_id: str) -> None:
        await self._http.request("DELETE", f"/projects/{project_id}/users/{user_id}")

    async def change_user_role(self, project_id: str, user_id: str, role: str) -> None:
        await self._http.request(
            "PATCH",
            f"/projects/{project_id}/users/{user_id}",
            json={"role": role},
        )

    def list_all(self, **params: object) -> AsyncPaginator[Project]:
        return self._list_all(self.list, **params)

    def list_users_all(
        self, id: str, **params: object
    ) -> AsyncPaginator[ProjectMember]:
        async def _fetch(
            cursor: str | None = None, **kw: object
        ) -> PaginatedList[ProjectMember]:
            return await self.list_users(id, cursor=cursor, **kw)  # type: ignore[arg-type]

        return self._list_all(_fetch, **params)
