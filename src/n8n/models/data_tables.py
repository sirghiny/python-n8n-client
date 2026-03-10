from __future__ import annotations

from enum import Enum
from typing import Any

from n8n.models._base import N8nModel


class ColumnType(str, Enum):
    string = "string"
    number = "number"
    boolean = "boolean"
    date = "date"
    json = "json"


class FilterType(str, Enum):
    and_ = "and"
    or_ = "or"


class FilterCondition(str, Enum):
    eq = "eq"
    neq = "neq"
    like = "like"
    ilike = "ilike"
    gt = "gt"
    gte = "gte"
    lt = "lt"
    lte = "lte"


class InsertReturnType(str, Enum):
    count = "count"  # type: ignore[assignment]  # shadows str.count builtin
    id = "id"
    all = "all"


class DataTableColumn(N8nModel):
    id: str | None = None
    name: str
    type: ColumnType
    index: int | None = None


class DataTable(N8nModel):
    id: str
    name: str
    columns: list[DataTableColumn]
    project_id: str
    created_at: str
    updated_at: str


class CreateDataTableRequest(N8nModel):
    name: str
    columns: list[DataTableColumn]


class UpdateDataTableRequest(N8nModel):
    name: str


class DataTableRow(N8nModel):
    id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @property
    def fields(self) -> dict[str, Any]:
        """Returns any dynamic columns stored on the row."""
        return self.model_extra or {}


class RowFilterCondition(N8nModel):
    column_name: str
    condition: FilterCondition
    value: Any


class RowFilter(N8nModel):
    type: FilterType = FilterType.and_
    filters: list[RowFilterCondition]


class InsertRowsRequest(N8nModel):
    data: list[dict[str, Any]]
    return_type: InsertReturnType = InsertReturnType.count


class UpdateRowsRequest(N8nModel):
    filter: RowFilter
    data: dict[str, Any]
    return_data: bool = False
    dry_run: bool = False


class UpsertRowRequest(N8nModel):
    filter: RowFilter
    data: dict[str, Any]
    return_data: bool = False
    dry_run: bool = False
