from typing import Optional

from fastapi import APIRouter, Depends, File, Path, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.storage.repository import StorageObjectRepository
from app.modules.storage.service import (
    CATEGORY_PATTERN,
    DEFAULT_CATEGORY,
    StorageObjectService,
    served_content_type,
)

router = APIRouter(prefix="/storage", tags=["Internal - Storage"])

MAX_PAGE_SIZE = 500
CompanyCode = Path(..., pattern=r"^[A-Za-z0-9_-]{1,50}$")


def get_service(db: AsyncSession = Depends(get_db)) -> StorageObjectService:
    return StorageObjectService(StorageObjectRepository(db))


@router.get("/by-code/{company_code}")
async def list_files_for_company(
    company_code: str = CompanyCode,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=MAX_PAGE_SIZE),
    category: Optional[str] = Query(None, max_length=50),
    service: StorageObjectService = Depends(get_service),
):
    return await service.filter(
        page=page, page_size=page_size, company_code=company_code, category=category
    )


@router.get("/by-code/{company_code}/usage")
async def storage_usage_for_company(
    company_code: str = CompanyCode,
    service: StorageObjectService = Depends(get_service),
):
    return await service.usage_for_company(company_code)


@router.get("/{id}")
async def get_file_metadata(
    id: int,
    company_code: str = Query(..., pattern=r"^[A-Za-z0-9_-]{1,50}$"),
    service: StorageObjectService = Depends(get_service),
):
    return await service.get_scoped(id, company_code)


@router.post("/by-code/{company_code}")
async def internal_upload_file(
    company_code: str = CompanyCode,
    file: UploadFile = File(...),
    category: str = Query(DEFAULT_CATEGORY, pattern=CATEGORY_PATTERN),
    service: StorageObjectService = Depends(get_service),
):
    return await service.upload(
        file=file, company_code=company_code, category=category, uploaded_by=None
    )


@router.get("/{file_id}/download")
async def internal_download_file(
    file_id: int,
    company_code: str = Query(..., pattern=r"^[A-Za-z0-9_-]{1,50}$"),
    service: StorageObjectService = Depends(get_service),
):
    instance, full_path = await service.resolve_download(file_id, company_code)
    return FileResponse(
        full_path,
        media_type=served_content_type(instance.storage_path),
        filename=instance.original_filename,
    )
