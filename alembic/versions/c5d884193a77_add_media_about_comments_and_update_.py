
"""add media about comments and update user avatar

Revision ID: c5d884193a77
Revises: 66e203ea48cc
Create Date: 2026-11-23 17:32:21.173540
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c5d884193a77"
down_revision: Union[str, Sequence[str], None] = "66e203ea48cc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # 1. 创建媒体资源表
    op.create_table(
        "media_asset",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("uploaded_by_user_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "size_bytes > 0",
            name="ck_media_asset_size_positive",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )

    op.create_index(
        "ix_media_asset_uploaded_by_user_id",
        "media_asset",
        ["uploaded_by_user_id"],
        unique=False,
    )

    # 2. 创建关于页面表
    op.create_table(
        "about_page",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("avatar_asset_id", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "id = 1",
            name="ck_about_pages_singleton",
        ),
        sa.ForeignKeyConstraint(
            ["avatar_asset_id"],
            ["media_asset.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 3. 创建评论表
    op.create_table(
        "comments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["article_id"],
            ["articles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_comments_article_id",
        "comments",
        ["article_id"],
        unique=False,
    )

    op.create_index(
        "ix_comments_user_id",
        "comments",
        ["user_id"],
        unique=False,
    )

    # 4. 修改 users 表
    # SQLite 不支持直接添加外键约束，
    # 使用 batch_alter_table 重建表。
    with op.batch_alter_table(
        "users",
        recreate="always",
    ) as batch_op:

        # 保留原有更新时间数据，只修改字段名称
        batch_op.alter_column(
            "Updated_at",
            new_column_name="updated_at",
            existing_type=sa.DateTime(),
            existing_nullable=False,
        )

        # 删除旧头像字段
        batch_op.drop_column("avatar")

        # 新增媒体资源 ID
        batch_op.add_column(
            sa.Column(
                "avatar_asset_id",
                sa.Integer(),
                nullable=True,
            )
        )

        # 添加头像资源外键
        batch_op.create_foreign_key(
            "fk_users_avatar_asset_id_media_asset",
            "media_asset",
            ["avatar_asset_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    """Downgrade schema."""

    # 1. 删除依赖媒体资源的关于页面表
    op.drop_table("about_page")

    # 2. 删除评论表
    op.drop_index(
        "ix_comments_user_id",
        table_name="comments",
    )
    op.drop_index(
        "ix_comments_article_id",
        table_name="comments",
    )
    op.drop_table("comments")

    # 3. 清理用户头像引用
    # 降级会删除整个媒体资源模块，因此先解除引用。
    op.execute(
        "UPDATE users SET avatar_asset_id = NULL"
    )

    # 媒体资源表即将删除，其数据不可能在降级后保留。
    op.execute(
        "DELETE FROM media_asset"
    )

    # 4. 恢复 users 表旧结构
    with op.batch_alter_table(
        "users",
        recreate="always",
    ) as batch_op:

        batch_op.drop_constraint(
            "fk_users_avatar_asset_id_media_asset",
            type_="foreignkey",
        )

        batch_op.drop_column("avatar_asset_id")

        batch_op.alter_column(
            "updated_at",
            new_column_name="Updated_at",
            existing_type=sa.DateTime(),
            existing_nullable=False,
        )

        batch_op.add_column(
            sa.Column(
                "avatar",
                sa.String(length=255),
                nullable=True,
            )
        )

    # 5. 删除媒体资源表
    op.drop_index(
        "ix_media_asset_uploaded_by_user_id",
        table_name="media_asset",
    )
    op.drop_table("media_asset")
