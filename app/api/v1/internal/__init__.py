from fastapi import APIRouter, Depends

from app.api.v1.internal.storage import router as storage_router
from app.core.auth import verify_internal_api_key

router = APIRouter(
    prefix="/internal",
    dependencies=[Depends(verify_internal_api_key)],
)

router.include_router(storage_router)
