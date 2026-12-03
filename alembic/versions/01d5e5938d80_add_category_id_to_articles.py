
"""add category_id to articles

Revision ID: 01d5e5938d80
Revises: 1e57ad442e6e
Create Date: 2026-11-17 21:07:53.841370

"""

"""
创建 categories 表
先有分类表，后续文章表才能建立指向它的外键。

创建分类索引
name 和 slug 都有唯一索引，防止数据库中出现重复值。

修改 articles 表
增加允许为空的 category_id，并建立外键。

创建 category_id 索引
提高根据分类查询文章时的效率。
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "01d5e5938d80"
down_revision: Union[str, Sequence[str], None] = "1e57ad442e6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # 1. 创建 categories 表
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 2. 创建分类名称唯一索引
    op.create_index(
        "ix_categories_name",
        "categories",
        ["name"],
        unique=True,
    )

    # 3. 创建分类 slug 唯一索引
    op.create_index(
        "ix_categories_slug",
        "categories",
        ["slug"],
        unique=True,
    )

    # 4. 给 articles 表增加 category_id 和外键
    with op.batch_alter_table("articles", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("category_id", sa.Integer(), nullable=True)
        )

        batch_op.create_foreign_key(
            "fk_articles_category_id_categories",
            "categories",
            ["category_id"],
            ["id"],
            ondelete="SET NULL",
        )

    # 5. 创建 category_id 普通索引
    op.create_index(
        "ix_articles_category_id",
        "articles",
        ["category_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    # 1. 删除文章 category_id 索引
    op.drop_index(
        "ix_articles_category_id",
        table_name="articles",
    )

    # 2. 删除文章分类外键和 category_id 字段
    with op.batch_alter_table("articles", schema=None) as batch_op:
        batch_op.drop_constraint(
            "fk_articles_category_id_categories",
            type_="foreignkey",
        )
        batch_op.drop_column("category_id")

    # 3. 删除分类索引
    op.drop_index(
        "ix_categories_slug",
        table_name="categories",
    )

    op.drop_index(
        "ix_categories_name",
        table_name="categories",
    )

    # 4. 删除 categories 表
    op.drop_table("categories")
