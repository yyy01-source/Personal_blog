"""
用户模块的数据校验与响应模型
校验前端传过来的请求数据，格式化返回给前端的响应数据
"""

from datetime import datetime
from pydantic import BaseModel,ConfigDict,EmailStr,Field
from app.modules.users.models import UserRole

# UserBase：用户基础共用模型（父类）
class UserBase(BaseModel):
    """用户基础数据结构"""
    username:str = Field(min_length=3,max_length=50,)
    email:EmailStr
    nickname:str = Field(min_length=1,max_length=50,)

# UserCreate：注册接口【接受前端提交的数据】
class UserCreate(UserBase):
    """创建用户时使用的数据，不包含密码"""
    pass

# UserUpdate：修改资料接口【接收前端提交的数据】
class UserUpdate(BaseModel):
    """用户修改个人资料时接收的数据"""
    nickname:str | None = Field(default = None,min_length=1,max_length=50,)


class UserAvatarUpdate(BaseModel):
    """修改用户头像时接收的数据"""

    avatar_asset_id: int | None


# UserResponse：私人用户资料
class UserResponse(UserBase):
    """返回给用户本人的完整资料"""
    model_config = ConfigDict(from_attributes=True)
    # 作用：支持直接把 SQLAlchemy 数据库 ORM 对象，自动转换成 Pydantic 模型

    id:int
    avatar_url:str | None   # 前端只需要图片访问地址，不需要关心数据库里的资源 ID
    role:UserRole
    created_at:datetime
    updated_at:datetime

# UserPublicResponse：公开用户资料
class UserPublicResponse(BaseModel):
    """返回给普通访客的公开用户资料"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str
    avatar_url: str | None