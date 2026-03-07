"""Data tables resource tests."""

from __future__ import annotations

import pytest
from pytest_httpx import HTTPXMock

from n8n.client import AsyncN8nClient
from n8n.models.data_tables import (
    ColumnType,
    CreateDataTableRequest,
    DataTableColumn,
    FilterCondition,
    FilterType,
    InsertRowsRequest,
    RowFilter,
    RowFilterCondition,
    UpdateDataTableRequest,
    UpdateRowsRequest,
)

BASE = "https://n8n.test"
KEY = "test-key"

TABLE_DATA = {
    "id": "dt1",
    "name": "leads",
    "columns": [{"id": "col1", "name": "email", "type": "string", "index": 0}],
    "projectId": "p1",
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z",
}
LIST_DATA = {"data": [TABLE_DATA], "nextCursor": None}
ROW_DATA = {
    "id": 1,
    "email": "alice@example.com",
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z",
}
ROWS_LIST = {"data": [ROW_DATA], "nextCursor": None}


@pytest.fixture
def client() -> AsyncN8nClient:
    return AsyncN8nClient(base_url=BASE, api_key=KEY)


async def test_list(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables", json=LIST_DATA)
    page = await client.data_tables.list()
    assert page.data[0].name == "leads"


async def test_create(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables",
        method="POST",
        status_code=201,
        json=TABLE_DATA,
    )
    table = await client.data_tables.create(
        CreateDataTableRequest(
            name="leads",
            columns=[DataTableColumn(name="email", type=ColumnType.string)],
        )
    )
    assert table.id == "dt1"


async def test_get(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables/dt1", json=TABLE_DATA)
    table = await client.data_tables.get("dt1")
    assert table.name == "leads"


async def test_update(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1",
        method="PATCH",
        json={**TABLE_DATA, "name": "customers"},
    )
    table = await client.data_tables.update(
        "dt1", UpdateDataTableRequest(name="customers")
    )
    assert table.name == "customers"


async def test_delete(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1", method="DELETE", status_code=204
    )
    await client.data_tables.delete("dt1")


async def test_list_rows(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables/dt1/rows", json=ROWS_LIST)
    page = await client.data_tables.list_rows("dt1")
    assert page.data[0].id == 1


async def test_insert_rows(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows", method="POST", json={"count": 2}
    )
    result = await client.data_tables.insert_rows(
        "dt1",
        InsertRowsRequest(
            data=[{"email": "alice@example.com"}, {"email": "bob@example.com"}]
        ),
    )
    assert result["count"] == 2


async def test_update_rows(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows/update",
        method="PATCH",
        json=True,
    )
    await client.data_tables.update_rows(
        "dt1",
        UpdateRowsRequest(
            filter=RowFilter(
                type=FilterType.and_,
                filters=[
                    RowFilterCondition(
                        column_name="email",
                        condition=FilterCondition.eq,
                        value="alice@example.com",
                    )
                ],
            ),
            data={"email": "new@example.com"},
        ),
    )


async def test_upsert_row(client, httpx_mock: HTTPXMock):
    from n8n.models.data_tables import UpsertRowRequest

    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows/upsert",
        method="POST",
        json=ROW_DATA,
    )
    await client.data_tables.upsert_row(
        "dt1",
        UpsertRowRequest(
            filter=RowFilter(
                filters=[
                    RowFilterCondition(
                        column_name="email",
                        condition=FilterCondition.eq,
                        value="alice@example.com",
                    )
                ]
            ),
            data={"email": "alice@example.com"},
        ),
    )


async def test_delete_rows(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows/delete",
        method="DELETE",
        json={"deleted": 2},
    )
    # No params → no query string, URL matches exactly
    result = await client.data_tables.delete_rows("dt1")
    assert result["deleted"] == 2


async def test_delete_rows_with_params(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows/delete?returnData=true&dryRun=false",
        method="DELETE",
        json={"deleted": 0},
    )
    result = await client.data_tables.delete_rows(
        "dt1", return_data=True, dry_run=False
    )
    assert result["deleted"] == 0


async def test_list_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [TABLE_DATA], "nextCursor": "p2"}
    p2 = {"data": [{**TABLE_DATA, "id": "dt2"}], "nextCursor": None}
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables", json=p1)
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables?cursor=p2", json=p2)
    results = await client.data_tables.list_all().collect()
    assert len(results) == 2


async def test_list_rows_all(client, httpx_mock: HTTPXMock):
    p1 = {"data": [ROW_DATA], "nextCursor": "p2"}
    p2 = {"data": [{**ROW_DATA, "id": 2}], "nextCursor": None}
    httpx_mock.add_response(url=f"{BASE}/api/v1/data-tables/dt1/rows", json=p1)
    httpx_mock.add_response(
        url=f"{BASE}/api/v1/data-tables/dt1/rows?cursor=p2", json=p2
    )
    results = await client.data_tables.list_rows_all("dt1").collect()
    assert len(results) == 2
