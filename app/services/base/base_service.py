from typing import Any, Dict, Generic, Type, TypeVar

from pydantic import BaseModel

from app.core.exceptions import NotFoundError
from app.core.lib.translate import get_translation
from app.core.responses import app_success, app_success_paginated

RepoT = TypeVar("RepoT")


class BaseService(Generic[RepoT]):
    """Generic CRUD service."""

    response_schema: Type[BaseModel]

    def __init__(self, repository: RepoT) -> None:
        self.repository = repository

    def serialize(self, instance: Any) -> Dict[str, Any]:
        return self.response_schema.model_validate(instance).model_dump(mode="json")

    async def _get_or_raise(self, id: Any, not_found_msg: str = None) -> Any:
        instance = await self.repository.get_by_id(id)
        if not instance:
            raise NotFoundError(not_found_msg or get_translation("record_not_found"))
        return instance

    async def filter(self, page: int = 1, page_size: int = 10, **filter_params: Any):
        filters = self.repository.build_filters(**filter_params)
        rows, total, pages = await self.repository.list_paginated(
            page=page, page_size=page_size, filters=filters,
        )
        return app_success_paginated(
            total_records=total,
            total_pages=pages,
            current_page=page,
            page_size=page_size,
            lists=[self.serialize(r) for r in rows],
        )

    async def get(self, id: Any, not_found_msg: str = None):
        instance = await self._get_or_raise(id, not_found_msg)
        return app_success(data=self.serialize(instance))
