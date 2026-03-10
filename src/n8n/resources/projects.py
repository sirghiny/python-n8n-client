from __future__ import annotations

import builtins

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.projects import (
    Project,
    ProjectMember,
    ProjectUserRelation,
)
from n8n.resources._base import BaseResource


class ProjectsResource(BaseResource):
    """Operations on /projects."""

    async def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Project]:
        """List projects with optional pagination."""
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", "/projects", params=params)
        return PaginatedList[Project].model_validate(resp.json())

    async def create(self, body: Project) -> None:
        """Create a new project. Returns None (201 no body)."""
        await self._http.request(
            "POST",
            "/projects",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )

    async def update(self, id: str, body: Project) -> None:
        """Update a project by ID. Returns None (204 no body)."""
        await self._http.request(
            "PUT",
            f"/projects/{id}",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )

    async def delete(self, id: str) -> None:
        """Delete a project by ID. Returns None (204 no body)."""
        await self._http.request("DELETE", f"/projects/{id}")

    async def list_users(
        self,
        id: str,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[ProjectMember]:
        """List users in a project with optional pagination."""
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", f"/projects/{id}/users", params=params)
        return PaginatedList[ProjectMember].model_validate(resp.json())

    async def add_users(
        self, id: str, relations: builtins.list[ProjectUserRelation]
    ) -> None:
        """Add users to a project. Returns None (201 no body)."""
        body = [r.model_dump(by_alias=True, exclude_unset=True) for r in relations]
        await self._http.request("POST", f"/projects/{id}/users", json=body)

    async def remove_user(self, project_id: str, user_id: str) -> None:
        """Remove a user from a project. Returns None (204 no body)."""
        await self._http.request("DELETE", f"/projects/{project_id}/users/{user_id}")

    async def change_user_role(self, project_id: str, user_id: str, role: str) -> None:
        """Change a user's role within a project. Returns None (204 no body)."""
        await self._http.request(
            "PATCH",
            f"/projects/{project_id}/users/{user_id}",
            json={"role": role},
        )

    def list_all(self, **params: object) -> AsyncPaginator[Project]:
        """Auto-paginating iterator over all projects."""
        return self._list_all(self.list, **params)

    def list_users_all(
        self, id: str, **params: object
    ) -> AsyncPaginator[ProjectMember]:
        """Auto-paginating iterator over all users in a project."""

        async def _fetch(
            cursor: str | None = None, **kw: object
        ) -> PaginatedList[ProjectMember]:
            return await self.list_users(
                id,
                cursor=cursor,
                **kw,  # type: ignore[arg-type]
            )

        return self._list_all(_fetch, **params)
