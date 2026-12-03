from __future__ import annotations

from datetime import UTC,datetime

from sqlalchemy import (
CheckConstraint,
DateTime,
ForeignKey,
Text,
)
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.db.base import Base

class AboutPage(Base):
    """个人博客的关于页面"""

    __tablename__ = "about_page"

    __table_args__ = (
        CheckConstraint(
            "id = 1",   # 数据库层强制约束：插入的行id必须等于一
            name="ck_about_pages_singleton",
        ),
    )

    # 主键 About页面固定只有一条记录,ID固定1
    id:Mapped[int] = mapped_column(
        primary_key=True,
        default=1,
    )

    # 页面正文,保存md原始文本,不保存渲染后HTML
    content:Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # 头像资源ID:关联Media模块的图片资源
    avatar_asset_id:Mapped[int | None] = mapped_column(
        ForeignKey(
            "media_asset.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    # 最近修改时间,记录About页面最后一次成功修改的时间
    updated_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda:datetime.now(UTC),
    )