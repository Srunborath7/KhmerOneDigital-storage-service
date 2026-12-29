from datetime import datetime, timezone

from sqlalchemy import BigInteger, Column, DateTime, Index, Integer, String

from app.core.database import Base


class StorageObject(Base):
    """One uploaded file's metadata.

    Bytes live on disk under `uploads/<company_code>/<YYYYMMDD>/<uuid><ext>`.
    """

    __tablename__ = "storage_object"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    content_type = Column(String(127), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    storage_path = Column(String(500), nullable=False, unique=True)
    company_code = Column(String(50), nullable=False)
    uploaded_by = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_storage_object_company", "company_code"),
    )
