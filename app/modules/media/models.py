
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Integer,
    String,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MediaAsset(Base):
    """媒体资源"""

    __tablename__ = "media_asset"

    __table_args__ = (
        CheckConstraint(
            "size_bytes > 0",
            name="ck_media_asset_size_positive",
        ),
    )

    # 资源 ID
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # 文件在存储系统中的唯一标识（将来从本地迁移到OSS时，不需要让业务模块直接处理文件路径）
    storage_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        unique=True,
    )

    # 用户上传时的原始文件名（主要用于后台展示）
    original_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # 文件 MIME 类型
    content_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # 文件大小，单位：字节
    size_bytes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # 上传时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    # 上传者 ID
    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )