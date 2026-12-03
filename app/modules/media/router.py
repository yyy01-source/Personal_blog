"""
媒体模块 API 路由。

负责接收图片上传请求，
并调用 MediaService 处理图片上传业务。
"""

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)

from app.modules.auth.dependencies import get_current_user
from app.modules.media.dependencies import get_media_service
from app.modules.media.schemas import MediaAssetResponse
from app.modules.media.service import MediaService
from app.modules.users.models import User

router = APIRouter(
    prefix="/media",
    tags=["媒体资源"],
)

@router.post(
    "/images",
    response_model=MediaAssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="上传图片",
)
def upload_image(
        file:UploadFile = File(...,description="需要上传的图片文件"),
        current_user: User = Depends(get_current_user),
        media_service: MediaService = Depends(get_media_service),
):
    """上传图片，并记录上传者。"""

    try:
        return media_service.upload_image(
            file=file.file,
            original_filename=file.filename,
            uploaded_by_user_id=current_user.id,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e