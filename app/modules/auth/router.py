"""
认证模块API路由
负责接收注册、登录、退出请求，并调用AuthService处理认证业务，管理session操作
"""
import base64
import uuid

from fastapi import APIRouter,Depends,HTTPException,status,Request,Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.schemas import (RegisterRequest,LoginRequest,AuthResponse)
from app.modules.auth.service import AuthService
from app.modules.auth.dependencies import get_current_user,get_current_admin_user
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse
from app.modules.users.service import UserService

from app.modules.media.dependencies import get_media_service
from app.modules.media.service import MediaService

from app.modules.auth.captcha import (
generate_captcha_code,
generate_captcha_image,
)
from app.modules.auth.captcha_store import CaptchaStore


router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

# 验证码存储实例
captcha_store = CaptchaStore(expire_seconds=300)

def get_auth_service(db: Session = Depends(get_db),)->AuthService:
    """获取认证服务对象"""
    return AuthService(db=db) # 接收数据库会话，新建一个实例

@router.get(
    "/captcha",
    summary="获取图片验证码",
)
def get_captcha(response:Response):
    """生成并返回图片验证码"""
    # 清理已经过期的验证码
    captcha_store.delete_expired()
    # 生成验证码
    captcha_code =generate_captcha_code()
    # 生成唯一验证码ID
    captcha_id = uuid.uuid4().hex
    # 保存验证码答案，默认有效期300秒
    captcha_store.save(
        captcha_id=captcha_id,
        code=captcha_code,
    )
    # 生成验证码图片
    image_bytes = generate_captcha_image(captcha_code)
    # 将图片转换为Base64
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    # 禁止浏览器缓存验证码
    response.headers["Cache-Control"] = "no-store"

    return {
        "captcha_id": captcha_id,
        "image": f"data:image/png;base64,{image_base64}",
    }


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
def register(
        data: RegisterRequest, # 请求体，自动校验
        service:AuthService = Depends(get_auth_service), # 业务层 AuthService 的实例对象
)->AuthResponse:
    """注册新用户"""

    # 第一步：校验验证码
    captcha_valid = captcha_store.verify(
        captcha_id=data.captcha_id,
        code=data.captcha_code,
    )
    if not captcha_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期，请重新获取",
        )

    # 第二步：注册用户
    try:
        service.register(data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e
    return AuthResponse(message="注册成功")

@router.post(
    "/login",
    response_model=AuthResponse,
    summary="用户登录",
)
def login(
        data: LoginRequest,
        request: Request,
        service: AuthService = Depends(get_auth_service),
)->AuthResponse:
    """用户登录，并建立Session"""

    # 第一步：校验验证码
    captcha_valid = captcha_store.verify(
        captcha_id=data.captcha_id,
        code=data.captcha_code,
    )
    if not captcha_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期，请重新获取",
        )

    # 第二步：验证用户名和密码
    user = service.authenticate(
        username=data.username,
        password=data.password,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    # 第三步：建立Session 将用户ID保存到Session中
    request.session.clear()
    request.session["user_id"] = user.id

    return AuthResponse(message="登录成功")

@router.post(
    "/logout",
    response_model=AuthResponse,
    summary="用户退出",
)
def logout(
        request: Request,
        current_user: User = Depends(get_current_user), # 依赖作用：必须已经登录才能调用登出接口
)->AuthResponse:
    """清除当前用户的登录状态"""
    request.session.clear() # 清空session里全部数据

    return AuthResponse(message="退出登录成功")

@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前用户"
)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    media_service: MediaService = Depends(get_media_service),
) -> UserResponse:
    """获取当前登录用户资料"""
    service = UserService(
        db=db,
        media_service=media_service,
    )

    return service.build_user_response(current_user)

@router.get(
    "/admin-check",
    summary="测试管理员权限",
)
def admin_check(current_admin: User = Depends(get_current_admin_user)):
    return {
        "message":"管理员权限验证通过",
        "username":current_admin.username,
        "role":current_admin.role.value,
    }