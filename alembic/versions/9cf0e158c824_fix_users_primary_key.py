
"""fix users primary key

Revision ID: 9cf0e158c824
Revises: 1d71129e5731
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9cf0e158c824"

down_revision: Union[str, Sequence[str], None] = "1d71129e5731"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """将 users 表的联合主键修复为 id 独立主键"""

    with op.batch_alter_table(
        "users",
        naming_convention={
            "pk": "pk_%(table_name)s",
        },
    ) as batch_op:

        # 删除原来的联合主键 (id, username)
        batch_op.drop_constraint(
            "pk_users",
            type_="primary",
        )

        # 将 id 设置为独立主键
        batch_op.create_primary_key(
            "pk_users",
            ["id"],
        )


def downgrade() -> None:
    """恢复原来的联合主键"""

    with op.batch_alter_table(
        "users",
        naming_convention={
            "pk": "pk_%(table_name)s",
        },
    ) as batch_op:

        # 删除 id 独立主键
        batch_op.drop_constraint(
            "pk_users",
            type_="primary",
        )

        # 恢复联合主键
        batch_op.create_primary_key(
            "pk_users",
            ["id", "username"],
        )
