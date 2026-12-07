
"""测试媒体资源 API 接口"""

from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.sessions import SessionMiddleware

from app.core.exceptions import BusinessValidationError
from app.core.handlers import register_exception_handlers
from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.media.dependencies import get_media_service
from app.modules.media.router import router as media_router
from app.modules.media.schemas import MediaAssetResponse


@pytest.fixture
def media_client(db):
    """创建只挂载 Media Router 的独立测试客户端。"""

    test_app = FastAPI()

    # 注册全局异常处理器
    register_exception_handlers(test_app)

    test_app.add_middleware(
        SessionMiddleware,
        secret_key="test-secret-key",
    )

    test_app.include_router(
        media_router,
        prefix="/api/v1",
    )

    def override_get_db():
        yield db

    test_app.dependency_overrides[get_db] = override_get_db

    with TestClient(test_app) as test_client:
        yield test_client

    test_app.dependency_overrides.clear()


def create_media_response():
    """构造模拟的图片上传响应。"""

    return MediaAssetResponse(
        id=1,
        original_filename="test.png",
        content_type="image/png",
        size_bytes=1024,
        url="/uploads/media/2026/11/test.png",
        created_at=datetime.now(timezone.utc),
    )


# ==================== POST：上传图片 ====================


def test_upload_image(
    media_client,
    normal_user,
):
    """登录用户成功上传图片。"""

    media_service = Mock()
    media_service.upload_image.return_value = create_media_response()

    media_client.app.dependency_overrides[get_current_user] = (
        lambda: normal_user
    )
    media_client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    response = media_client.post(
        "/api/v1/media/images",
        files={
            "file": (
                "test.png",
                b"fake image content",
                "image/png",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 1
    assert data["original_filename"] == "test.png"
    assert data["content_type"] == "image/png"
    assert data["size_bytes"] == 1024
    assert data["url"] == "/uploads/media/2026/11/test.png"
    assert "created_at" in data

    media_service.upload_image.assert_called_once()

    call_kwargs = media_service.upload_image.call_args.kwargs

    assert call_kwargs["original_filename"] == "test.png"
    assert call_kwargs["uploaded_by_user_id"] == normal_user.id
    assert hasattr(call_kwargs["file"], "read")


def test_upload_image_with_admin(
    media_client,
    admin_user,
):
    """管理员也可以上传图片。"""

    media_service = Mock()
    media_service.upload_image.return_value = create_media_response()

    media_client.app.dependency_overrides[get_current_user] = (
        lambda: admin_user
    )
    media_client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    response = media_client.post(
        "/api/v1/media/images",
        files={
            "file": (
                "test.png",
                b"fake image content",
                "image/png",
            )
        },
    )

    assert response.status_code == 201

    call_kwargs = media_service.upload_image.call_args.kwargs

    assert call_kwargs["uploaded_by_user_id"] == admin_user.id


def test_upload_image_without_login(media_client):
    """未登录用户不能上传图片。"""

    response = media_client.post(
        "/api/v1/media/images",
        files={
            "file": (
                "test.png",
                b"fake image content",
                "image/png",
            )
        },
    )

    assert response.status_code == 401


def test_upload_image_service_error(
    media_client,
    normal_user,
):
    """Service 抛出 BusinessValidationError 时，全局异常处理器返回 HTTP 400。"""

    media_service = Mock()
    media_service.upload_image.side_effect = BusinessValidationError(
        "不支持的图片格式"
    )

    media_client.app.dependency_overrides[get_current_user] = (
        lambda: normal_user
    )
    media_client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    response = media_client.post(
        "/api/v1/media/images",
        files={
            "file": (
                "test.gif",
                b"fake image content",
                "image/gif",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "不支持的图片格式"


def test_upload_image_without_file(
    media_client,
    normal_user,
):
    """上传请求缺少文件时，返回 HTTP 422。"""

    media_client.app.dependency_overrides[get_current_user] = (
        lambda: normal_user
    )

    response = media_client.post(
        "/api/v1/media/images",
    )

    assert response.status_code == 422
