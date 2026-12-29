"""Create storage_object table.

Revision ID: 001_create_storage_object
Revises:
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_create_storage_object"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "storage_object",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=127), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("company_code", sa.String(length=50), nullable=False),
        sa.Column("uploaded_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_path"),
    )
    op.create_index("ix_storage_object_id", "storage_object", ["id"], unique=False)
    op.create_index("ix_storage_object_category", "storage_object", ["category"], unique=False)
    op.create_index("idx_storage_object_company", "storage_object", ["company_code"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_storage_object_company", table_name="storage_object")
    op.drop_index("ix_storage_object_category", table_name="storage_object")
    op.drop_index("ix_storage_object_id", table_name="storage_object")
    op.drop_table("storage_object")
