"""测试 About 页面 API 接口"""

from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.sessions import SessionMiddleware

from app.core.exceptions import NotFoundError
from app.core.handlers import register_exception_handlers
from app.modules.about.router import router as about_router
from app.modules.about.dependencies import get_about_service
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import UserRole


@pytest.fixture
def about_client():
    """创建只挂载 About Router 的独立测试客户端。"""

    test_app = FastAPI()

    register_exception_handlers(test_app)

    test_app.add_middleware(
        SessionMiddleware,
        secret_key="test-secret-key",
    )

    test_app.include_router(
        about_router,
        prefix="/api/v1",
    )

    with TestClient(test_app) as test_client:
        yield test_client

    test_app.dependency_overrides.clear()


def create_about_response():
    """构造模拟的 About 页面响应。"""

    return {
        "content": "# 关于我\n\n这是测试内容。",
        "avatar_url": "/uploads/media/test.png",
        "updated_at": datetime.now(timezone.utc),
    }


def create_user(role):
    """构造用于权限测试的用户对象。"""

    user = Mock()
    user.id = 1
    user.role = role

    return user


# ==================== GET：获取 About 页面 ====================


def test_get_about_page_without_login(about_client):
    """未登录访客可以获取 About 页面。"""

    about_service = Mock()
    about_service.get_about_page.return_value = create_about_response()

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )

    response = about_client.get("/api/v1/about")

    assert response.status_code == 200

    data = response.json()

    assert data["content"] == "# 关于我\n\n这是测试内容。"
    assert data["avatar_url"] == "/uploads/media/test.png"
    assert "updated_at" in data

    about_service.get_about_page.assert_called_once_with()


def test_get_about_page_with_normal_user(about_client):
    """普通用户可以获取 About 页面。"""

    about_service = Mock()
    about_service.get_about_page.return_value = create_about_response()

    normal_user = create_user(UserRole.USER)

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )
    about_client.app.dependency_overrides[get_current_user] = (
        lambda: normal_user
    )

    response = about_client.get("/api/v1/about")

    assert response.status_code == 200


def test_get_about_page_service_error(about_client):
    """About 页面未初始化时，返回 HTTP 404。"""

    about_service = Mock()
    about_service.get_about_page.side_effect = NotFoundError(
        "About 页面尚未初始化"
    )

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )

    response = about_client.get("/api/v1/about")

    assert response.status_code == 404
    assert response.json()["detail"] == "About 页面尚未初始化"


def test_get_about_page_image_error(about_client):
    """头像资源不存在时，GET 接口返回 HTTP 404。"""

    about_service = Mock()
    about_service.get_about_page.side_effect = NotFoundError(
        "图片资源不存在"
    )

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )

    response = about_client.get("/api/v1/about")

    assert response.status_code == 404
    assert response.json()["detail"] == "图片资源不存在"


# ==================== PUT：更新 About 页面 ====================


def test_update_about_page_with_admin(about_client):
    """管理员可以更新 About 页面。"""

    about_service = Mock()
    about_service.update_about_page.return_value = create_about_response()

    admin_user = create_user(UserRole.ADMIN)

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )
    about_client.app.dependency_overrides[get_current_user] = (
        lambda: admin_user
    )

    response = about_client.put(
        "/api/v1/about",
        json={
            "content": "# 更新后的关于页面",
            "avatar_asset_id": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["content"] == "# 关于我\n\n这是测试内容。"
    assert data["avatar_url"] == "/uploads/media/test.png"

    about_service.update_about_page.assert_called_once()

    about_data = about_service.update_about_page.call_args.args[0]

    assert about_data.content == "# 更新后的关于页面"
    assert about_data.avatar_asset_id == 1


def test_update_about_page_without_login(about_client):
    """未登录用户不能更新 About 页面。"""

    response = about_client.put(
        "/api/v1/about",
        json={
            "content": "# 更新内容",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "请先登录"


def test_update_about_page_with_normal_user(about_client):
    """普通用户不能更新 About 页面。"""

    normal_user = create_user(UserRole.USER)

    about_client.app.dependency_overrides[get_current_user] = (
        lambda: normal_user
    )

    response = about_client.put(
        "/api/v1/about",
        json={
            "content": "# 更新内容",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "没有管理员权限"


def test_update_about_page_service_error(about_client):
    """更新时头像资源不存在，返回 HTTP 404。"""

    about_service = Mock()
    about_service.update_about_page.side_effect = NotFoundError(
        "图片资源不存在"
    )

    admin_user = create_user(UserRole.ADMIN)

    about_client.app.dependency_overrides[get_about_service] = (
        lambda: about_service
    )
    about_client.app.dependency_overrides[get_current_user] = (
        lambda: admin_user
    )

    response = about_client.put(
        "/api/v1/about",
        json={
            "content": "# 更新内容",
            "avatar_asset_id": 999,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "图片资源不存在"


def test_update_about_page_without_content(about_client):
    """更新请求缺少必填 content 时，返回 HTTP 422。"""

    admin_user = create_user(UserRole.ADMIN)

    about_client.app.dependency_overrides[get_current_user] = (
        lambda: admin_user
    )

    response = about_client.put(
        "/api/v1/about",
        json={
            "avatar_asset_id": 1,
        },
    )

    assert response.status_code == 422


def test_update_about_page_with_empty_content(about_client):
    """更新请求的 content 为空白字符串时，返回 HTTP 422。"""

    admin_user = create_user(UserRole.ADMIN)

    about_client.app.dependency_overrides[get_current_user] = (
        lambda: admin_user
    )

    response = about_client.put(
        "/api/v1/about",
        json={
            "content": "   ",
        },
    )

    assert response.status_code == 422