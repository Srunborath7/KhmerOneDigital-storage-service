from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class StorageObjectResponse(BaseModel):
    id: int
    company_code: str
    category: str
    original_filename: str
    size_bytes: int
    content_type: str
    storage_path: str
    uploaded_by: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
