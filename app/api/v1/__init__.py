from fastapi import APIRouter

from app.api.v1.internal import router as internal_router
from app.api.v1.storage import router as storage_router

router = APIRouter(prefix="/api/v1")

router.include_router(storage_router)
router.include_router(internal_router)
