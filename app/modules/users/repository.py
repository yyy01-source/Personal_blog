"""
Repository 层(仓库模式)。它负责用户数据的数据库访问：查询、创建用户（不负责注册规则、密码加密或权限判断）。
把数据库操作单独拿出来，和接口业务逻辑分开，控制器只调用仓库方法，不直接写SQL语句
Repository：只写纯粹数据库查询 / 增删代码，不做业务判断
"""
import email

from sqlalchemy import select
from sqlalchemy.orm import Session

# 导入数据库ORM模型User、Pydantic注册模型UserCreate
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate

class UserRepository:
    """用户数据访问层"""

    # 构造函数：接收数据库会话db，保存为实例属性self.db
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self,user_id: int) -> User | None:
        """根据ID查询用户"""
        statement = select(User).where(User.id == user_id)
        return self.db.execute(statement).scalar() # 返回查到的第一条记录

    def get_by_username(self,username: str) -> User | None:
        """根据用户名查询用户"""
        statement = select(User).where(User.username == username)
        return self.db.execute(statement).scalar()
    # 注册的时候用来检查用户名是否已经被占用

    def get_by_email(self,email: str) -> User | None:
        """根据邮箱查询用户"""
        statement = select(User).where(User.email == email)
        return self.db.execute(statement).scalar()
    # 注册时检查邮箱是否已注册

    # 入参：前端传过来经过Pydantic校验后的注册数据；加密后的密码（业务层提前加密好传进来）
    def create(self, user_data: UserCreate,hashed_password:str) -> User:
        """创建用户记录"""
        user = User(
            username=user_data.username,
            email=str(user_data.email),
            nickname=user_data.nickname,
            hashed_password=hashed_password,
        )
        self.db.add(user) # 新建ORM对象，映射数据库users表
        self.db.flush() # 同步到数据库，生成自增id，但不提交事务
        return user

    def update_nickname(
            self,
            user: User,
            nickname: str,
    ) -> User:
        """更新用户昵称"""
        user.nickname = nickname
        self.db.flush()

        return user

    def update_avatar(
            self,
            user: User,
            avatar_asset_id: int | None,
    ) -> User:
        """更新用户头像资源 ID"""
        user.avatar_asset_id = avatar_asset_id
        self.db.flush()
        return user

    def delete(self,user:User):
        """删除用户记录"""
        self.db.delete(user) # 标记这的对象为待删除
        self.db.flush() # 执行 delete SQL，同样**需要外层 commit 才会最终生效**