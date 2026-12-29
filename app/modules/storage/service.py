"""Upload, list, fetch, and delete a company's files."""
import asyncio
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Iterable, Optional
from zoneinfo import ZoneInfo

from fastapi import UploadFile

from app.core.config import settings
from app.core.enum import StatusCode
from app.core.exceptions import NotFoundError, ValidationError
from app.core.lib.translate import get_translation
from app.core.responses import app_success
from app.modules.storage.repository import StorageObjectRepository
from app.modules.storage.schemas import StorageObjectResponse
from app.services.base.base_service import BaseService

UPLOAD_ROOT = Path(settings.UPLOAD_ROOT)
MAX_SIZE_BYTES = 50 * 1024 * 1024
DEFAULT_CATEGORY = "general"
_CHUNK_BYTES = 1024 * 1024
CATEGORY_PATTERN = r"^[a-z0-9_-]{1,50}$"

# Allow-list of safe file types; markup and executables (.html, .svg, .js, .exe) are excluded.
ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
    ".bmp": "image/bmp",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".rtf": "application/rtf",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".zip": "application/zip",
}

LOCAL_TZ = ZoneInfo("Asia/Phnom_Penh")

_UNSAFE_SEGMENT_CHARS = re.compile(r"[^a-z0-9_-]+")


def company_folder(company_code: str) -> str:
    """Return a single safe directory name derived from `company_code`."""
    segment = _UNSAFE_SEGMENT_CHARS.sub("-", (company_code or "").strip().lower()).strip("-")[:100]
    if not segment:
        raise ValidationError(get_translation("invalid_parameters"))
    return segment


def served_content_type(storage_path: str) -> str:
    """Determine served Content-Type from file extension."""
    return ALLOWED_TYPES.get(Path(storage_path).suffix.lower(), "application/octet-stream")


class _FileTooLarge(Exception):
    pass


def _copy_limited(src: BinaryIO, dest: Path) -> int:
    """Copy `src` to `dest` in chunks, refusing past MAX_SIZE_BYTES."""
    size = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "wb") as out:
        while chunk := src.read(_CHUNK_BYTES):
            size += len(chunk)
            if size > MAX_SIZE_BYTES:
                raise _FileTooLarge()
            out.write(chunk)
    return size


def remove_stored_files(storage_paths: Iterable[str]) -> None:
    """Delete stored files and any empty parent directories under UPLOAD_ROOT."""
    root = UPLOAD_ROOT.resolve()
    for storage_path in storage_paths:
        full_path = (UPLOAD_ROOT / storage_path).resolve()
        if root not in full_path.parents:
            continue
        full_path.unlink(missing_ok=True)
        parent = full_path.parent
        while parent != root and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent


class StorageObjectService(BaseService[StorageObjectRepository]):
    response_schema = StorageObjectResponse

    async def upload(
        self,
        file: UploadFile,
        company_code: str,
        category: str = DEFAULT_CATEGORY,
        uploaded_by: Optional[str] = None,
    ):
        ext = Path(file.filename or "").suffix.lower()
        content_type = ALLOWED_TYPES.get(ext)
        if content_type is None:
            raise ValidationError(get_translation("file_type_not_allowed"))

        folder = company_folder(company_code)
        date_folder = datetime.now(LOCAL_TZ).strftime("%Y%m%d")
        stored_filename = f"{uuid.uuid4()}{ext}"
        relative_path = f"{folder}/{date_folder}/{stored_filename}"
        full_path = UPLOAD_ROOT / relative_path

        await file.seek(0)
        try:
            size = await asyncio.to_thread(_copy_limited, file.file, full_path)
        except _FileTooLarge:
            await asyncio.to_thread(remove_stored_files, [relative_path])
            raise ValidationError(get_translation("file_too_large"))
        except Exception:
            await asyncio.to_thread(remove_stored_files, [relative_path])
            raise

        try:
            instance = await self.repository.create(
                company_code=company_code,
                category=category or DEFAULT_CATEGORY,
                original_filename=(file.filename or stored_filename)[:255],
                size_bytes=size,
                content_type=content_type,
                storage_path=relative_path,
                uploaded_by=uploaded_by,
            )
        except Exception:
            await asyncio.to_thread(remove_stored_files, [relative_path])
            raise
        return app_success(code=StatusCode.CREATED, data=self.serialize(instance))

    async def usage_for_company(self, company_code: str):
        total_files, total_bytes = await self.repository.usage_for_company(company_code)
        return app_success(
            data={
                "company_code": company_code,
                "total_files": total_files,
                "total_bytes": total_bytes,
            }
        )

    async def _get_scoped_or_raise(self, id: int, company_code: str):
        instance = await self.repository.get_scoped(id, company_code)
        if not instance:
            raise NotFoundError(get_translation("record_not_found"))
        return instance

    async def get_scoped(self, id: int, company_code: str):
        return app_success(data=self.serialize(await self._get_scoped_or_raise(id, company_code)))

    async def resolve_download(self, id: int, company_code: str):
        instance = await self._get_scoped_or_raise(id, company_code)
        full_path = UPLOAD_ROOT / instance.storage_path
        if not await asyncio.to_thread(full_path.is_file):
            raise NotFoundError(get_translation("file_missing"))
        return instance, full_path

    async def delete_scoped(self, id: int, company_code: str):
        instance = await self._get_scoped_or_raise(id, company_code)
        storage_path = instance.storage_path
        deleted = await self.repository.delete(instance)
        await asyncio.to_thread(remove_stored_files, [storage_path])
        return app_success(data=self.serialize(deleted))
