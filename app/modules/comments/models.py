# 开启前向引用注解（允许类里写还没导入的类，比如Article、User）
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import(
    DateTime,
    ForeignKey,
    Integer,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

# TYPE_CHECKING 只有IDE做类型检查的时候为True；程序真正跑的时候是False
# 这样就不会在运行时循环导入（User里面导入Comment，Comment里面导入User）
if TYPE_CHECKING:
    from app.modules.users.models import User
    from app.modules.articles.models import Article

class Comment(Base):
    """评论ORM模型"""

    __tablename__ = "comments"

    # 主键
    id:Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # 评论内容
    content:Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # 评论所属文章
    article_id:Mapped[int] = mapped_column(
        ForeignKey('articles.id',ondelete='CASCADE'),
        nullable=False,
        index=True,
    )

    # 评论作者
    user_id:Mapped[int] = mapped_column(
        ForeignKey('users.id',ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )

    # 创建时间
    created_at:Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )


    # 所属文章
    article:Mapped[Article] = relationship(
        "Article",
        back_populates="comments",
    )
    # 评论作者
    user:Mapped[User] = relationship(
        "User",
        back_populates="comments",
    )