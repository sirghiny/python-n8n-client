from __future__ import annotations

from typing import Any

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.data_tables import (
    CreateDataTableRequest,
    DataTable,
    DataTableRow,
    InsertRowsRequest,
    UpdateDataTableRequest,
    UpdateRowsRequest,
    UpsertRowRequest,
)
from n8n.resources._base import BaseResource


class DataTablesResource(BaseResource):
    async def list(
        self,
        *,
        filter: str | None = None,
        sort_by: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[DataTable]:
        params = {
            "filter": filter,
            "sortBy": sort_by,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/data-tables", params=params)
        return PaginatedList[DataTable].model_validate(resp.json())

    async def create(self, body: CreateDataTableRequest) -> DataTable:
        resp = await self._http.request(
            "POST",
            "/data-tables",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return DataTable.model_validate(resp.json())

    async def get(self, id: str) -> DataTable:
        resp = await self._http.request("GET", f"/data-tables/{id}")
        return DataTable.model_validate(resp.json())

    async def update(self, id: str, body: UpdateDataTableRequest) -> DataTable:
        resp = await self._http.request(
            "PATCH",
            f"/data-tables/{id}",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return DataTable.model_validate(resp.json())

    async def delete(self, id: str) -> None:
        await self._http.request("DELETE", f"/data-tables/{id}")

    async def list_rows(
        self,
        id: str,
        *,
        filter: str | None = None,
        sort_by: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[DataTableRow]:
        params = {
            "filter": filter,
            "sortBy": sort_by,
            "search": search,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", f"/data-tables/{id}/rows", params=params)
        return PaginatedList[DataTableRow].model_validate(resp.json())

    async def insert_rows(self, id: str, body: InsertRowsRequest) -> Any:
        resp = await self._http.request(
            "POST",
            f"/data-tables/{id}/rows",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return resp.json()

    async def update_rows(self, id: str, body: UpdateRowsRequest) -> Any:
        resp = await self._http.request(
            "PATCH",
            f"/data-tables/{id}/rows/update",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return resp.json()

    async def upsert_row(self, id: str, body: UpsertRowRequest) -> Any:
        resp = await self._http.request(
            "POST",
            f"/data-tables/{id}/rows/upsert",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return resp.json()

    async def delete_rows(
        self,
        id: str,
        *,
        filter: str | None = None,
        return_data: bool | None = None,
        dry_run: bool | None = None,
    ) -> Any:
        params = {
            "filter": filter,
            "returnData": return_data,
            "dryRun": dry_run,
        }
        resp = await self._http.request(
            "DELETE", f"/data-tables/{id}/rows/delete", params=params
        )
        return resp.json()

    def list_all(self, **params: object) -> AsyncPaginator[DataTable]:
        return self._list_all(self.list, **params)

    def list_rows_all(self, id: str, **params: object) -> AsyncPaginator[DataTableRow]:
        async def _fetch(
            cursor: str | None = None, **kw: object
        ) -> PaginatedList[DataTableRow]:
            return await self.list_rows(id, cursor=cursor, **kw)  # type: ignore[arg-type]

        return self._list_all(_fetch, **params)
