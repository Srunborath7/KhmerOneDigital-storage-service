from typing import Any, List, Optional

from sqlalchemy import func, select
from sqlalchemy.sql import ColumnElement

from app.modules.storage.models import StorageObject
from app.repositories.base.base_repository import BaseRepository


class StorageObjectRepository(BaseRepository[StorageObject]):
    model_class = StorageObject

    async def get_scoped(self, id: Any, company_code: str) -> Optional[StorageObject]:
        """Fetch one file only if it belongs to `company_code`."""
        result = await self.session.execute(
            select(StorageObject).where(
                StorageObject.id == id,
                StorageObject.company_code == company_code,
            )
        )
        return result.scalars().first()

    async def usage_for_company(self, company_code: str) -> tuple[int, int]:
        """Return (file count, total bytes) for one company."""
        row = (
            await self.session.execute(
                select(
                    func.count(StorageObject.id),
                    func.coalesce(func.sum(StorageObject.size_bytes), 0),
                ).where(StorageObject.company_code == company_code)
            )
        ).one()
        return int(row[0] or 0), int(row[1] or 0)

    def build_filters(
        self,
        company_code: Optional[str] = None,
        category: Optional[str] = None,
        **_: Any,
    ) -> List[ColumnElement]:
        filters: List[ColumnElement] = []
        if company_code:
            filters.append(StorageObject.company_code == company_code)
        if category:
            filters.append(StorageObject.category == category)
        return filters

    def default_order_by(self) -> List[ColumnElement]:
        return [StorageObject.id.desc()]
