"""
APIRouter：FastAPI 用来拆分多个模块接口（用户、文章、认证分开写路由），避免全部堆在 main.py
Router:对外暴露接口地址，接收 HTTP 请求，调用 Service 业务层，捕获异常并返回响应
"""

from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.media.dependencies import get_media_service
from app.modules.media.service import MediaService
from app.modules.users.models import User
from app.modules.users.schemas import (
    UserAvatarUpdate,
    UserResponse,
    UserPublicResponse,
    UserUpdate,
)
from app.modules.users.service import UserService

router = APIRouter(
    prefix="/users", # 这个路由下所有接口url前面自动加上/users
    tags=["users"], # 在swagger接口文档里归类到Users分组
)

def get_user_service(
    db: Session = Depends(get_db),
    media_service: MediaService = Depends(get_media_service),
) -> UserService:
    """创建用户服务对象"""
    return UserService(
        db=db,
        media_service=media_service,
    )

@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前登录用户完整资料",
)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """获取当前登录用户的完整资料"""
    return service.get_user_response(current_user.id)

@router.get(
    "/{user_id}",
    response_model=UserPublicResponse,
    summary="获取用户资料",
)
def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service),
) -> UserPublicResponse:
    """根据用户 ID 获取用户资料"""
    try:
        return service.get_public_user_response(user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
        # 保留原始异常堆栈信息，方便开发环境查看报错日志


@router.put(
    "/me",
    response_model=UserResponse,
    summary="修改当前用户资料",
)
def update_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """修改当前登录用户的资料"""
    try:
        return service.update_profile(
            user_id=current_user.id,
            user_data=user_data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.put(
    "/me/avatar",
    response_model=UserResponse,
    summary="修改当前用户头像",
)
def update_avatar(
    avatar_data: UserAvatarUpdate,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """修改当前登录用户的头像"""
    try:
        return service.update_avatar(
            user_id=current_user.id,
            avatar_asset_id=avatar_data.avatar_asset_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
