"""
专门处理登录、注册这类身份认证业务
分层关系：认证接口路由 → AuthService → UserService → UserRepository → 数据库
"""
from sqlalchemy.orm import Session

from app.core.security import hash_password,verify_password
from app.modules.auth.schemas import RegisterRequest # 注册请求的Pydantic模型
from app.modules.users.models import User # 用户ORM模型
from app.modules.users.schemas import UserCreate # 用户注册schema
from app.modules.users.service import UserService # 用户业务层

class AuthService:
    """身份认证业务服务"""
    def __init__(self,db:Session) -> None:
        self.user_service = UserService(db)
        # 构造函数接收数据库会话db，直接实例化UserService

    def register(self,data:RegisterRequest) -> User:
        """注册用户"""

        # 1.将请求认证转换为用户创建数据
        user_data = UserCreate(
            username=data.username,
            email=data.email,
            nickname=data.nickname,
        )
        # 2.对密码进行哈希处理
        hashed_password = hash_password(data.password)
        # 3.调用UserService创建用户
        return self.user_service.register_user(
            user_data=user_data,
            hashed_password=hashed_password,
        )

    def authenticate(self,username:str,password:str) -> User | None:
        """验证用户身份"""

        user = self.user_service.get_user_by_username(username)

        if user is None:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        return user