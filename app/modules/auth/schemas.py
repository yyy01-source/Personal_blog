"""
注册、登录请求体模型
下面几个是接口接收前端JSON的校验模型
"""
from pydantic import BaseModel,EmailStr,Field

class RegisterRequest(BaseModel):
    """用户注册请求"""
    username: str = Field(min_length=3,max_length=50,)
    email: EmailStr
    nickname: str = Field(min_length=1,max_length=50,)
    password: str = Field(min_length=8,max_length=128,)

    # 验证码唯一标识
    captcha_id: str = Field(min_length=1, max_length=64)

    # 验证码内容，固定为 6 位
    captcha_code: str = Field(min_length=6, max_length=6)

class LoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(min_length=3,max_length=50,)
    password: str = Field(min_length=8,max_length=128,)

    # 验证码唯一标识
    captcha_id: str = Field(min_length=1, max_length=64)

    # 验证码内容，固定为6位
    captcha_code: str = Field(min_length=6, max_length=6)

class AuthResponse(BaseModel):
    """认证响应操作"""
    message:str