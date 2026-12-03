from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import (
DateTime,
ForeignKey,
Integer,
String,
Table,
Column,
func,
)
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.db.base import Base
if TYPE_CHECKING:
    from app.modules.articles.models import Article

# 文章与标签的多对多关联表
article_tags = Table(
    "article_tags",
    Base.metadata,
    Column(
        "article_id",
        Integer,
        ForeignKey("articles.id",ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        Integer,
        ForeignKey("tags.id",ondelete="CASCADE"),
        primary_key=True,
    ),
)

class Tag(Base):
    """文章标签模型"""

    __tablename__ = "tags"

    id:Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        index=True,
    )

    name:Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    created_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    articles:Mapped[list["Article"]] = relationship(
        "Article",
        secondary=article_tags, # 指定多对多中间表
        back_populates="tags",  # 建立双向ORM关系
        passive_deletes=True,   # 删除时依赖数据库外键级联
    )