"""Replace descending expression index on audit_logs with standard composite index.

Revision ID: 0002_audit_log_standard_index
Revises: 0001_initial_schema
Create Date: 2026-12-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002_audit_log_standard_index"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_audit_logs_user_created_desc", table_name="audit_logs")
    op.create_index("ix_audit_logs_user_created", "audit_logs", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_user_created", table_name="audit_logs")
    op.create_index(
        "ix_audit_logs_user_created_desc",
        "audit_logs",
        ["user_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
