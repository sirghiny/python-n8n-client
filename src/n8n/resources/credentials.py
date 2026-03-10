from __future__ import annotations

from typing import Any

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.credentials import (
    Credential,
    CredentialListItem,
    CredentialResponse,
    CredentialUpdate,
)
from n8n.resources._base import BaseResource


class CredentialsResource(BaseResource):
    """Operations on /credentials."""

    async def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[CredentialListItem]:
        """List credentials with optional pagination."""
        params = {"limit": limit, "cursor": cursor}
        resp = await self._http.request("GET", "/credentials", params=params)
        return PaginatedList[CredentialListItem].model_validate(resp.json())

    async def create(self, body: Credential) -> CredentialResponse:
        """Create a new credential."""
        resp = await self._http.request(
            "POST",
            "/credentials",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return CredentialResponse.model_validate(resp.json())

    async def update(self, id: str, body: CredentialUpdate) -> CredentialResponse:
        """Update a credential by ID."""
        resp = await self._http.request(
            "PATCH",
            f"/credentials/{id}",
            json=body.model_dump(by_alias=True, exclude_unset=True),
        )
        return CredentialResponse.model_validate(resp.json())

    async def delete(self, id: str) -> Credential:
        """Delete a credential by ID."""
        resp = await self._http.request("DELETE", f"/credentials/{id}")
        return Credential.model_validate(resp.json())

    async def get_schema(self, type_name: str) -> dict[str, Any]:
        """Get the JSON schema for a credential type."""
        resp = await self._http.request("GET", f"/credentials/schema/{type_name}")
        result: dict[str, Any] = resp.json()
        return result

    async def transfer(self, id: str, destination_project_id: str) -> None:
        """Transfer a credential to another project."""
        await self._http.request(
            "PUT",
            f"/credentials/{id}/transfer",
            json={"destinationProjectId": destination_project_id},
        )

    def list_all(self, **params: object) -> AsyncPaginator[CredentialListItem]:
        """Auto-paginating iterator over all credentials."""
        return self._list_all(self.list, **params)
