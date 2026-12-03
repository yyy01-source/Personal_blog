"""
Category 模型
"""

from datetime import datetime

from sqlalchemy import DateTime,Integer,String,func
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.db.base import Base
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.modules.articles.models import Article

class Category(Base):
    """文章分类模型"""

    __tablename__ = "categories"

    id:Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    name:Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    slug:Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )

    description:Mapped[str|None] = mapped_column(
        String(255),
        nullable=True,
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

    # ORM 关系属性
    articles:Mapped[list["Article"]] = relationship(
        "Article",
        back_populates="category",
        passive_deletes=True,   #让 ORM 在删除父对象时依赖数据库的外键级联行为
    )