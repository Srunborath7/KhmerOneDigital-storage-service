from typing import Any, Generic, List, Optional, Sequence, Tuple, Type, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic async repository — pure data access, no serialisation."""

    model_class: Type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, id: Any) -> Optional[ModelT]:
        result = await self.session.execute(
            select(self.model_class).where(self.model_class.id == id)
        )
        return result.scalars().first()

    async def create(self, **kwargs: Any) -> ModelT:
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def save(self, instance: ModelT) -> ModelT:
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> ModelT:
        await self.session.delete(instance)
        await self.session.commit()
        return instance

    async def list_paginated(
        self,
        page: int = 1,
        page_size: int = 10,
        filters: Optional[Sequence[ColumnElement]] = None,
        order_by: Optional[Sequence[ColumnElement]] = None,
    ) -> Tuple[List[ModelT], int, int]:
        page = max(page, 1)
        page_size = max(page_size, 1)

        where = filters or []
        order = order_by if order_by is not None else self.default_order_by()

        total_records: int = (
            await self.session.execute(
                select(func.count()).select_from(self.model_class).where(*where)
            )
        ).scalar_one()

        stmt = select(self.model_class).where(*where)
        if order:
            stmt = stmt.order_by(*order)
        offset = (page - 1) * page_size
        rows = (
            await self.session.execute(stmt.offset(offset).limit(page_size))
        ).scalars().all()

        total_pages = (total_records + page_size - 1) // page_size if total_records else 0
        return list(rows), total_records, total_pages

    def build_filters(self, **kwargs: Any) -> List[ColumnElement]:
        return []

    def default_order_by(self) -> List[ColumnElement]:
        return []
