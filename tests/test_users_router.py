
"""测试用户模块 API 接口"""

from io import BytesIO
from unittest.mock import Mock

import pytest
from PIL import Image

from app.modules.media.dependencies import get_media_service
from app.modules.media.service import MediaService
from app.modules.media.local_storage import LocalStorage


# ==================== 测试 Fixtures ====================


@pytest.fixture
def media_service(db, tmp_path):
    """创建使用临时目录的 MediaService"""

    storage = LocalStorage(
        base_dir=tmp_path,
        base_url="/media",
    )

    return MediaService(db, storage)


@pytest.fixture
def create_image():
    """生成测试图片"""

    def _create_image(image_format="JPEG"):
        file = BytesIO()

        image = Image.new("RGB", (100, 100), color="red")
        image.save(file, format=image_format)
        file.seek(0)

        return file

    return _create_image


@pytest.fixture
def user_client(client):
    """创建带有模拟 MediaService 的用户测试客户端"""

    media_service_mock = Mock()
    media_service_mock.get_image_url.return_value = (
        "/media/test-avatar.jpg"
    )

    client.app.dependency_overrides[get_media_service] = (
        lambda: media_service_mock
    )

    return client


# ==================== GET：公开用户资料 ====================


def test_get_public_user_profile(
    user_client,
    normal_user,
):
    """公开资料不应泄露 username 和 email"""

    response = user_client.get(
        f"/api/v1/users/{normal_user.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == normal_user.id
    assert data["nickname"] == normal_user.nickname
    assert data["avatar_url"] is None

    assert "username" not in data
    assert "email" not in data
    assert "role" not in data


def test_get_public_user_profile_with_avatar(
    client,
    db,
    normal_user,
    media_service,
    create_image,
):
    """公开资料应正确返回用户头像 URL"""

    asset = media_service.upload_image(
        create_image(),
        original_filename="avatar.jpg",
        uploaded_by_user_id=normal_user.id,
        is_avatar=True,
    )

    normal_user.avatar_asset_id = asset.id
    db.commit()

    client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    response = client.get(
        f"/api/v1/users/{normal_user.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["avatar_url"] == asset.url
    assert "username" not in data
    assert "email" not in data


# ==================== GET：当前登录用户资料 ====================


def test_get_current_user_profile_without_login(
    user_client,
):
    """未登录用户不能获取当前用户完整资料"""

    response = user_client.get("/api/v1/users/me")

    assert response.status_code == 401


def test_get_current_user_profile(
    user_client,
    normal_user,
    login_user,
):
    """登录用户可以获取自己的完整资料"""

    login_user(normal_user.username)

    response = user_client.get("/api/v1/users/me")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == normal_user.id
    assert data["username"] == normal_user.username
    assert data["email"] == normal_user.email
    assert data["nickname"] == normal_user.nickname
    assert data["role"] == normal_user.role.value

    assert "created_at" in data
    assert "updated_at" in data


# ==================== PUT：修改用户资料 ====================


def test_update_user_profile(
    user_client,
    normal_user,
    login_user,
):
    """登录用户可以修改自己的昵称"""

    login_user(normal_user.username)

    response = user_client.put(
        "/api/v1/users/me",
        json={
            "nickname": "新昵称",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["nickname"] == "新昵称"
    assert data["username"] == normal_user.username
    assert data["email"] == normal_user.email


# ==================== PUT：修改用户头像 ====================


def test_update_user_avatar(
    client,
    normal_user,
    login_user,
    media_service,
    create_image,
):
    """登录用户可以将自己的图片设置为头像"""

    asset = media_service.upload_image(
        create_image(),
        original_filename="avatar.jpg",
        uploaded_by_user_id=normal_user.id,
        is_avatar=True,
    )

    client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    login_user(normal_user.username)

    response = client.put(
        "/api/v1/users/me/avatar",
        json={
            "avatar_asset_id": asset.id,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["avatar_url"] == asset.url


def test_update_user_avatar_with_other_users_asset(
    client,
    normal_user,
    create_user,
    login_user,
    media_service,
    create_image,
):
    """用户不能使用其他用户上传的图片作为头像"""

    other_user = create_user("other_user")

    asset = media_service.upload_image(
        create_image(),
        original_filename="other-avatar.jpg",
        uploaded_by_user_id=other_user.id,
        is_avatar=True,
    )

    client.app.dependency_overrides[get_media_service] = (
        lambda: media_service
    )

    login_user(normal_user.username)

    response = client.put(
        "/api/v1/users/me/avatar",
        json={
            "avatar_asset_id": asset.id,
        },
    )

    assert response.status_code == 403
