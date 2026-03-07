from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class N8nModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
        from_attributes=True,
        extra="allow",
    )


T = TypeVar("T", bound=N8nModel)


class PaginatedList(N8nModel, Generic[T]):
    data: list[T]
    next_cursor: str | None = None
