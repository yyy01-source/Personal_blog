"""
About 模块 API 路由。

提供 About 页面公开读取和管理员更新接口。
"""

from fastapi import APIRouter, Depends, HTTPException,status

from app.modules.about.dependencies import get_about_service
from app.modules.about.schemas import AboutUpdate,AboutResponse
from app.modules.about.service import AboutService
from app.modules.auth.dependencies import get_current_admin_user

router = APIRouter(
    prefix="/about",
    tags=["关于页面"],
)

@router.get(
    "",
    response_model=AboutResponse,
    summary="获取 About 页面",
)
def get_about_page(
        about_service: AboutService = Depends(get_about_service),
)->AboutResponse:
    """公开获取 About 页面内容"""

    try:
        return about_service.get_about_page()
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.put(
    "",
    response_model=AboutResponse,
    summary="更新 About 页面",
)
def update_about_page(
        about_data: AboutUpdate,
        about_service: AboutService = Depends(get_about_service),
        current_admin=Depends(get_current_admin_user),
)->AboutResponse:
    """管理员更新 About 页面。"""
    try:
        return about_service.update_about_page(about_data)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e