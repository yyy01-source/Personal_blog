
from __future__ import annotations

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import(
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.db.base import Base
from app.modules.users.models import User
from app.modules.categories.models import Category
from app.modules.tags.models import Tag,article_tags
if TYPE_CHECKING:
    from app.modules.comments.models import Comment


class ArticleStatus(str,PyEnum):
    """文章状态"""
    DRAFT = "draft"
    PUBLISHED = "published"

class Article(Base):
    """文章 ORM 模型"""

    __tablename__ = "articles"

    # 联合索引，给status + published_at建索引，当查询【查询所有已发布文章，按发布时间排序】查询速度更快
    __table_args__ = (
        Index(
            "ix_articles_status_published_at",
            "status",
            "published_at",
        ),
    )

    # 主键
    id:Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # 文章基本信息
    title:Mapped[Text] = mapped_column(
        String(200),
        nullable=False,
    )

    slug:Mapped[Text] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    summary:Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    content:Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    cover_image:Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # 文章浏览量
    view_count:Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    # 文章状态
    status:Mapped[ArticleStatus] = mapped_column(
        Enum(
            ArticleStatus,
            name="article_status",
            native_enum=False,  # 底层用字符串存储
            values_callable=lambda enum_cls:[item.value for  item in enum_cls], # 枚举可用的值
        ),
        default=ArticleStatus.DRAFT,    # Python/ORM层默认
        server_default=ArticleStatus.DRAFT.value,   # 数据库层默认
        nullable=False,
    )

    # 作者外键
    author_id:Mapped[int] = mapped_column(
        ForeignKey("users.id",ondelete="RESTRICT"), # 数据库层面的外键约束,保证作者ID必须对应users表中的真实用户
        nullable=False,
        index=True,
    )

    # 分类外键
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),  # 删除分类时，将关联文章的category_id设置为NULL
        nullable=True,
        index=True,
    )

    # 发布时间
    published_at:Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # 时间字段
    created_at:Mapped[datetime | None] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    updated_at:Mapped[datetime | None] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ORM关系:文章所属作者 relationship:允许我们通过article.author获取对应的User对象
    # 注意:User模型也需要建立反向关系
    # 文章-用户：多对一
    author:Mapped[User] = relationship(
        "User",
        back_populates="articles",  # 双向关联
    )
    # 文章所属分类
    category:Mapped[Category|None] = relationship(
        "Category",
        back_populates="articles",
    )
    # 文章-评论：一对多
    comments:Mapped[list["Comment"]] = relationship(
        "Comment",
        back_populates="article",
        cascade="all,delete-orphan",    # 评论脱离文章自动删除
        passive_deletes=True,   # 删除文章时不用ORM先查询所有评论,直接由数据库外键执行级联删除(配合CASCADE)
    )



    # 文章标签
    tags:Mapped[list["Tag"]] = relationship(
        "Tag",
        secondary=article_tags,
        back_populates="articles",
        passive_deletes=True,
    )