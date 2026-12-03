
"""测试标签 API 接口"""

import pytest

from app.modules.tags.models import Tag


# ========================================== 公开查询接口 ======================================================

def test_list_tags(client, db):
    """测试获取标签列表"""

    db.add_all([
        Tag(name="Python"),
        Tag(name="FastAPI"),
    ])
    db.commit()

    response = client.get("/api/v1/tags/")

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2
    assert {tag["name"] for tag in data} == {"Python", "FastAPI"}


def test_get_tag(client, db):
    """测试根据 ID 获取标签"""

    tag = Tag(name="Python")
    db.add(tag)
    db.commit()
    db.refresh(tag)

    response = client.get(f"/api/v1/tags/{tag.id}")

    assert response.status_code == 200
    assert response.json()["id"] == tag.id
    assert response.json()["name"] == "Python"


def test_get_nonexistent_tag(client):
    """测试获取不存在的标签"""

    response = client.get("/api/v1/tags/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "标签不存在"


# ========================================== 创建标签接口 ======================================================

def test_create_tag(client, admin_user, login_user):
    """测试管理员创建标签"""

    login_user(admin_user.username)

    response = client.post(
        "/api/v1/tags/",
        json={"name": "Python"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "Python"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_tag_without_login(client):
    """测试未登录用户不能创建标签"""

    response = client.post(
        "/api/v1/tags/",
        json={"name": "Python"},
    )

    assert response.status_code == 401


def test_create_tag_with_normal_user(client, normal_user, login_user):
    """测试普通用户不能创建标签"""

    login_user(normal_user.username)

    response = client.post(
        "/api/v1/tags/",
        json={"name": "Python"},
    )

    assert response.status_code == 403


def test_create_duplicate_tag(client, db, admin_user, login_user):
    """测试创建重复名称的标签"""

    db.add(Tag(name="Python"))
    db.commit()

    login_user(admin_user.username)

    response = client.post(
        "/api/v1/tags/",
        json={"name": "Python"},
    )

    assert response.status_code == 409


# ========================================== 更新标签接口 ======================================================

def test_update_tag(client, db, admin_user, login_user):
    """测试管理员局部更新标签"""

    tag = Tag(name="Python")
    db.add(tag)
    db.commit()
    db.refresh(tag)

    login_user(admin_user.username)

    response = client.patch(
        f"/api/v1/tags/{tag.id}",
        json={"name": "FastAPI"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "FastAPI"


def test_update_tag_with_duplicate_name(
    client,
    db,
    admin_user,
    login_user,
):
    """测试更新为其他标签已使用的名称"""

    db.add_all([
        Tag(name="Python"),
        Tag(name="FastAPI"),
    ])
    db.commit()

    tag = db.query(Tag).filter(Tag.name == "Python").first()

    login_user(admin_user.username)

    response = client.patch(
        f"/api/v1/tags/{tag.id}",
        json={"name": "FastAPI"},
    )

    assert response.status_code == 409


def test_update_nonexistent_tag(client, admin_user, login_user):
    """测试更新不存在的标签"""

    login_user(admin_user.username)

    response = client.patch(
        "/api/v1/tags/999",
        json={"name": "Python"},
    )

    assert response.status_code == 404


def test_update_tag_without_login(client, db):
    """测试未登录用户不能更新标签"""

    tag = Tag(name="Python")
    db.add(tag)
    db.commit()
    db.refresh(tag)

    response = client.patch(
        f"/api/v1/tags/{tag.id}",
        json={"name": "FastAPI"},
    )

    assert response.status_code == 401


# ========================================== 删除标签接口 ======================================================

def test_delete_tag(client, db, admin_user, login_user):
    """测试管理员删除标签"""

    tag = Tag(name="Python")
    db.add(tag)
    db.commit()
    db.refresh(tag)

    tag_id = tag.id

    login_user(admin_user.username)

    response = client.delete(f"/api/v1/tags/{tag_id}")

    assert response.status_code == 204

    assert db.get(Tag, tag_id) is None


def test_delete_nonexistent_tag(client, admin_user, login_user):
    """测试删除不存在的标签"""

    login_user(admin_user.username)

    response = client.delete("/api/v1/tags/999")

    assert response.status_code == 404


def test_delete_tag_with_normal_user(
    client,
    db,
    normal_user,
    login_user,
):
    """测试普通用户不能删除标签"""

    tag = Tag(name="Python")
    db.add(tag)
    db.commit()
    db.refresh(tag)

    login_user(normal_user.username)

    response = client.delete(f"/api/v1/tags/{tag.id}")

    assert response.status_code == 403
