
"""create_articles_table

Revision ID: 1e57ad442e6e
Revises: 9cf0e158c824
Create Date: 2026-11-13 16:11:16.649461

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "1e57ad442e6e"
down_revision: Union[str, Sequence[str], None] = "9cf0e158c824"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # 创建文章表
    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("cover_image", sa.String(length=255), nullable=True),
        sa.Column(
            "view_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "draft",
                "published",
                name="article_status",
                native_enum=False,
            ),
            server_default="draft",
            nullable=False,
        ),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )

    # 创建索引
    op.create_index(
        "ix_articles_status_published_at",
        "articles",
        ["status", "published_at"],
        unique=False,
    )

    op.create_index(
        "ix_articles_author_id",
        "articles",
        ["author_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    # 删除索引
    op.drop_index(
        "ix_articles_author_id",
        table_name="articles",
    )

    op.drop_index(
        "ix_articles_status_published_at",
        table_name="articles",
    )

    # 删除文章表
    op.drop_table("articles")
