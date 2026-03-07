from __future__ import annotations

from typing import Any, List

from n8n._pagination import AsyncPaginator
from n8n.models._base import PaginatedList
from n8n.models.executions import Execution, ExecutionStatus, StopManyRequest
from n8n.models.tags import Tag
from n8n.resources._base import BaseResource


class ExecutionsResource(BaseResource):
    async def list(
        self,
        *,
        status: ExecutionStatus | str | None = None,
        workflow_id: str | None = None,
        project_id: str | None = None,
        include_data: bool | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> PaginatedList[Execution]:
        params = {
            "status": status.value if isinstance(status, ExecutionStatus) else status,
            "workflowId": workflow_id,
            "projectId": project_id,
            "includeData": include_data,
            "limit": limit,
            "cursor": cursor,
        }
        resp = await self._http.request("GET", "/executions", params=params)
        return PaginatedList[Execution].model_validate(resp.json())

    async def get(self, id: int, *, include_data: bool | None = None) -> Execution:
        params = {"includeData": include_data}
        resp = await self._http.request("GET", f"/executions/{id}", params=params)
        return Execution.model_validate(resp.json())

    async def delete(self, id: int) -> Execution:
        resp = await self._http.request("DELETE", f"/executions/{id}")
        return Execution.model_validate(resp.json())

    async def retry(self, id: int, *, load_workflow: bool | None = None) -> Execution:
        body: dict[str, Any] | None = None
        if load_workflow is not None:
            body = {"loadWorkflow": load_workflow}
        resp = await self._http.request("POST", f"/executions/{id}/retry", json=body)
        return Execution.model_validate(resp.json())

    async def stop(self, id: int) -> Execution:
        resp = await self._http.request("POST", f"/executions/{id}/stop")
        return Execution.model_validate(resp.json())

    async def stop_many(self, body: StopManyRequest) -> dict[str, Any]:
        resp = await self._http.request(
            "POST",
            "/executions/stop",
            json=body.model_dump(by_alias=True, exclude_none=True),
        )
        return resp.json()

    async def get_tags(self, id: int) -> List[Tag]:
        resp = await self._http.request("GET", f"/executions/{id}/tags")
        return [Tag.model_validate(t) for t in resp.json()]

    async def update_tags(self, id: int, tag_ids: List[str]) -> List[Tag]:
        body = [{"id": tid} for tid in tag_ids]
        resp = await self._http.request("PUT", f"/executions/{id}/tags", json=body)
        return [Tag.model_validate(t) for t in resp.json()]

    def list_all(self, **params: object) -> AsyncPaginator[Execution]:
        return self._list_all(self.list, **params)
