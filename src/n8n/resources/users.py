from __future__ import annotations

import builtins

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.users import User, UserCreate
from n8n.resources._base import BaseResource


class UsersResource(BaseResource):
    """Operations on /users."""

    async def list(
        self,
        *,
        include_role: bool | None = None,
        project_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[User]:
        """List users with optional filtering and pagination."""
        params = {
            "includeRole": include_role,
            "projectId": project_id,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/users", params=params)
        return PaginatedList[User].model_validate(resp.json())

    async def create(self, users: builtins.list[UserCreate]) -> builtins.list[User]:
        """Invite one or more users."""
        body = [u.model_dump(by_alias=True, exclude_unset=True) for u in users]
        resp = await self._http.request("POST", "/users", json=body)
        return [User.model_validate(u) for u in resp.json()]

    async def get(self, id: str, *, include_role: bool | None = None) -> User:
        """Get a user by ID."""
        params = {"includeRole": include_role}
        resp = await self._http.request("GET", f"/users/{id}", params=params)
        return User.model_validate(resp.json())

    async def delete(self, id: str) -> None:
        """Delete a user by ID. Returns None (204 no body)."""
        await self._http.request("DELETE", f"/users/{id}")

    async def change_role(self, id: str, new_role_name: str) -> None:
        """Change a user's global role."""
        await self._http.request(
            "PATCH",
            f"/users/{id}/role",
            json={"newRoleName": new_role_name},
        )

    def list_all(self, **params: object) -> AsyncPaginator[User]:
        """Auto-paginating iterator over all users."""
        return self._list_all(self.list, **params)
