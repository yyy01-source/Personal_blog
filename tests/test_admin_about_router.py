
"""测试 About 后台管理页面路由"""

import pytest

from app.modules.about.models import AboutPage
from app.modules.media.models import MediaAsset


@pytest.fixture
def about_page(db):
    """创建一条 About 页面记录"""

    about = AboutPage(
        id=1,
        content="# 原始内容",
        avatar_asset_id=None,
    )

    db.add(about)
    db.commit()
    db.refresh(about)

    return about


@pytest.fixture
def create_media_asset(db):
    """创建测试用媒体资源"""

    def _create_media_asset(asset_id=12):
        asset = MediaAsset(
            id=asset_id,
            storage_key=f"test/{asset_id}.jpg",
            original_filename="test.jpg",
            content_type="image/jpeg",
            size_bytes=1024,
            uploaded_by_user_id=None,
        )

        db.add(asset)
        db.commit()
        db.refresh(asset)

        return asset

    return _create_media_asset


# ==================== POST：更新 About 页面 ====================


def test_admin_update_about_content(
    client,
    db,
    admin_user,
    login_user,
    about_page,
):
    """管理员可以正常更新 About 正文"""

    login_user(admin_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 更新后的内容",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/admin/about"

    db.refresh(about_page)

    assert about_page.content == "# 更新后的内容"
    assert about_page.avatar_asset_id is None


def test_admin_update_about_keep_avatar(
    client,
    db,
    admin_user,
    login_user,
    about_page,
    create_media_asset,
):
    """管理员不操作头像时，保留原头像"""

    create_media_asset(12)

    about_page.avatar_asset_id = 12
    db.commit()

    login_user(admin_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 修改正文",
            "avatar_asset_id": "unchanged",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    db.refresh(about_page)

    assert about_page.content == "# 修改正文"
    assert about_page.avatar_asset_id == 12


def test_admin_update_about_change_avatar(
    client,
    db,
    admin_user,
    login_user,
    about_page,
    create_media_asset,
):
    """管理员可以更换头像"""

    create_media_asset(12)

    login_user(admin_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 修改正文",
            "avatar_asset_id": "12",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    db.refresh(about_page)

    assert about_page.content == "# 修改正文"
    assert about_page.avatar_asset_id == 12


def test_admin_update_about_clear_avatar(
    client,
    db,
    admin_user,
    login_user,
    about_page,
    create_media_asset,
):
    """管理员可以清除头像"""

    create_media_asset(12)

    about_page.avatar_asset_id = 12
    db.commit()

    login_user(admin_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 修改正文",
            "avatar_asset_id": "clear",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    db.refresh(about_page)

    assert about_page.content == "# 修改正文"
    assert about_page.avatar_asset_id is None


def test_admin_update_about_invalid_avatar_id(
    client,
    admin_user,
    login_user,
    about_page,
):
    """不存在的媒体资源不能被设置为头像"""

    login_user(admin_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 修改正文",
            "avatar_asset_id": "999",
        },
        follow_redirects=False,
    )

    assert response.status_code == 400


def test_update_about_without_login(
    client,
    about_page,
):
    """未登录用户不能修改 About 页面"""

    response = client.post(
        "/admin/about",
        data={
            "content": "# 非法修改",
        },
        follow_redirects=False,
    )

    assert response.status_code == 401


def test_update_about_with_normal_user(
    client,
    normal_user,
    login_user,
    about_page,
):
    """普通用户不能修改 About 页面"""

    login_user(normal_user.username)

    response = client.post(
        "/admin/about",
        data={
            "content": "# 非法修改",
        },
        follow_redirects=False,
    )

    assert response.status_code == 403
