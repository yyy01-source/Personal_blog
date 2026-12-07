"""
业务逻辑层（Service），承接路由接口，调用 Repository（仓库层）操作数据库。
Service：业务规则校验、事务控制、异常处理
"""
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ConflictError

# ORM 模型、仓库类、Pydantic注册模型UserCreate
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate,UserResponse,UserUpdate,UserPublicResponse

class MediaServiceProtocol(Protocol):
    """媒体服务接口：定义用户模块需要的媒体能力"""

    def get_image_url(self,asset_id:int) -> str:
        ...
    def validate_image_owner(
            self,
            asset_id:int,
            user_id:int,
    )->object:
        ...

class UserService:
    """用户业务服务层"""

    def __init__(
            self,
            db:Session,
            media_service:MediaServiceProtocol | None = None,
    ):
        self.repository = UserRepository(db) # 实例化仓库对象
        self.db = db # 保留数据库会话，用来做commit/rollback事务
        self.media_service = media_service

    def _get_media_service(self)->MediaServiceProtocol:
        """获取媒体服务，避免在未注入时调用媒体功能"""

        if self.media_service is None:
            raise RuntimeError("尚未注入 MediaService")

        return self.media_service



    def get_user(self,user_id:int) -> User:
        """根据ID获取用户ORM对象"""
        user = self.repository.get_by_id(user_id) # 调用仓库方法去数据库查询用户
        if user is None:
            raise NotFoundError("用户不存在")
        return user

    def get_user_by_username(self,username:str) -> User | None:
        """根据用户名查询用户"""
        return self.repository.get_by_username(username)
    # 让AuthService通过UserService查询用户而不是越过Service直接访问Repository


    def register_user(self,user_data:UserCreate,hashed_password:str) -> User:
        """注册用户"""
        if self.repository.get_by_username(user_data.username):
            raise ConflictError("用户名已存在")
        if self.repository.get_by_email(user_data.email):
            raise ConflictError("邮箱已被注册")

        try:
            # 调用仓库创建数据库ORM对象，内部执行flush()
            user = self.repository.create(
                user_data=user_data,
                hashed_password=hashed_password,
            )
            self.db.commit() # 提交事务，数据永久保存
            self.db.refresh(user) # 重新从数据库加载最新数据到ORM对象

            return user
        except Exception:
            self.db.rollback()
            raise

    def build_user_response(self, user: User) -> UserResponse:
        """将 User ORM 对象转换为用户响应模型"""

        media_service = self._get_media_service()

        avatar_url = None

        if user.avatar_asset_id is not None:
            avatar_url = media_service.get_image_url(
                user.avatar_asset_id
            )

        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            nickname=user.nickname,
            avatar_url=avatar_url,
            role=user.role,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    def build_public_user_response(
            self,
            user: User,
    ) -> UserPublicResponse:
        """构建公开用户资料响应"""

        avatar_url = None

        if user.avatar_asset_id is not None:
            media_service = self._get_media_service()
            avatar_url = media_service.get_image_url(
                user.avatar_asset_id
            )

        return UserPublicResponse(
            id=user.id,
            nickname=user.nickname,
            avatar_url=avatar_url,
        )

    def get_user_response(self, user_id: int) -> UserResponse:
        """获取用户资料响应"""

        user = self.get_user(user_id)

        return self.build_user_response(user)

    def get_public_user_response(
            self,
            user_id: int,
    ) -> UserPublicResponse:
        """获取公开用户资料"""

        user = self.get_user(user_id)

        return self.build_public_user_response(user)

    def update_profile(
            self,
            user_id: int,
            user_data: UserUpdate,
    ) -> UserResponse:
        """修改用户个人资料"""

        user = self.get_user(user_id)

        try:
            if user_data.nickname is not None:
                self.repository.update_nickname(
                    user=user,
                    nickname=user_data.nickname,
                )

            self.db.commit()
            self.db.refresh(user)

            return self.build_user_response(user)

        except Exception:
            self.db.rollback()
            raise

    def update_avatar(
            self,
            user_id: int,
            avatar_asset_id: int | None,
    )->UserResponse:
        """修改用户头像"""

        user = self.get_user(user_id)

        try:
            # 设置新头像前，验证资源归属
            if avatar_asset_id is not None:
                media_service = self._get_media_service()

                media_service.validate_image_owner(
                    asset_id=avatar_asset_id,
                    user_id=user_id,
                )

            # 更新头像资源 ID
            self.repository.update_avatar(
                user=user,
                avatar_asset_id=avatar_asset_id,
            )
            self.db.commit()
            self.db.refresh(user)

            return self.build_user_response(user)
        except Exception:
            self.db.rollback()
            raise
