from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    get_current_company_code,
    get_current_user_id,
    require_permission,
)
from app.core.database import get_db
from app.modules.storage.repository import StorageObjectRepository
from app.modules.storage.service import (
    CATEGORY_PATTERN,
    DEFAULT_CATEGORY,
    StorageObjectService,
    served_content_type,
)

router = APIRouter(prefix="/storage", tags=["Storage"])


def get_service(db: AsyncSession = Depends(get_db)) -> StorageObjectService:
    return StorageObjectService(StorageObjectRepository(db))


@router.post("", dependencies=[Depends(require_permission("storage.upload"))])
async def upload_file(
    file: UploadFile = File(...),
    category: str = Form(DEFAULT_CATEGORY, pattern=CATEGORY_PATTERN),
    company_code: str = Depends(get_current_company_code),
    uploaded_by: str = Depends(get_current_user_id),
    service: StorageObjectService = Depends(get_service),
):
    return await service.upload(
        file, company_code=company_code, category=category, uploaded_by=uploaded_by
    )


@router.get("", dependencies=[Depends(require_permission("storage.view"))])
async def list_files(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    category: Optional[str] = Query(None, max_length=50),
    company_code: str = Depends(get_current_company_code),
    service: StorageObjectService = Depends(get_service),
):
    return await service.filter(
        page=page, page_size=page_size, company_code=company_code, category=category
    )


@router.get("/{id}", dependencies=[Depends(require_permission("storage.view"))])
async def get_file(
    id: int,
    company_code: str = Depends(get_current_company_code),
    service: StorageObjectService = Depends(get_service),
):
    return await service.get_scoped(id, company_code)


@router.get("/{id}/download", dependencies=[Depends(require_permission("storage.view"))])
async def download_file(
    id: int,
    company_code: str = Depends(get_current_company_code),
    service: StorageObjectService = Depends(get_service),
):
    instance, full_path = await service.resolve_download(id, company_code)
    return FileResponse(
        full_path,
        media_type=served_content_type(instance.storage_path),
        filename=instance.original_filename,
    )


@router.delete("/{id}", dependencies=[Depends(require_permission("storage.delete"))])
async def delete_file(
    id: int,
    company_code: str = Depends(get_current_company_code),
    service: StorageObjectService = Depends(get_service),
):
    return await service.delete_scoped(id, company_code)
