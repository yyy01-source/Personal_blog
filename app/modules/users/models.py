"""映射数据库表，管数据库"""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean,DateTime,Enum,Integer,String,func,ForeignKey
from sqlalchemy.orm import Mapped,mapped_column,relationship
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.modules.articles.models import Article
    from app.modules.comments.models import Comment

from app.db.base import Base

# 枚举 FastAPI 自动识别`PyEnum`，请求校验、接口文档（Swagger UI）都会自动识别枚举选项
class UserRole(str,PyEnum):
    """用户角色"""
    USER = "user"
    ADMIN = "admin"

class User(Base):
    """用户实体"""

    __tablename__ = "users" # 数据库中真实表名

    # id主键
    id:Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True, # 建立索引
    )

    # 用户名
    username:Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    # 邮箱
    email:Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # 加密后的密码
    hashed_password:Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # 昵称
    nickname:Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    # 头像资源 ID，可为空
    avatar_asset_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_asset.id", ondelete="RESTRICT"),
        nullable=True,
    )

    # 用户角色枚举字段
    role:Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            native_enum=False, # sql不支持原生数据库枚举，适配SQLite，把枚举以字符串形式存在数据库里（"user"/"admin"）
            values_callable=lambda enum_cls:[member.value for member in enum_cls],
        ),
        default=UserRole.USER,
        nullable=False,
    )

    # 创建时间
    created_at:Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(), # 插入这条记录时在数据库自动生成当前时间（直接操作数据库也会）
        nullable=False,
    )

    # 更新时间
    updated_at:Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(), # 新增记录时填入创建时间
        onupdate=func.now(), # 这条记录被修改时自动刷新为当前时间
        nullable=False,
    )

    # 用户-文章：一对多
    articles:Mapped[list["Article"]] = relationship(
        "Article",
        back_populates="author",
    )
    # 用户-评论：一对多
    comments:Mapped[list["Comment"]] = relationship(
        "Comment",
        back_populates="user",
        passive_deletes="all",  # 把删除逻辑交给数据库外键,不在python ORM层面加载对象删除(配合"RESTRICT")
    )