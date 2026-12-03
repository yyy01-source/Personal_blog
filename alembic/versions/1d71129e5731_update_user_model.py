
"""update user model

Revision ID: 1d71129e5731
Revises: 6d555f1568f6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1d71129e5731"
down_revision: Union[str, Sequence[str], None] = "6d555f1568f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # SQLite 使用批量迁移修改字段类型
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "nickname",
            existing_type=sa.String(length=255),
            type_=sa.String(length=50),
            existing_nullable=False,
        )


def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "nickname",
            existing_type=sa.String(length=50),
            type_=sa.String(length=255),
            existing_nullable=False,
        )
