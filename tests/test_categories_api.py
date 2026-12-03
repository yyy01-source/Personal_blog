
import pytest

from app.modules.articles.models import Article
from app.modules.categories.models import Category


BASE_URL = "/api/v1/categories"


def test_create_category(client, admin_user, login_user):
    login_user("test_admin")

    response = client.post(
        BASE_URL,
        json={
            "name": "Python",
            "description": "Python 学习笔记",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Python"
    assert data["slug"] == "python"
    assert data["description"] == "Python 学习笔记"


def test_create_category_with_custom_slug(client, admin_user, login_user):
    login_user("test_admin")

    response = client.post(
        BASE_URL,
        json={
            "name": "Python",
            "slug": "python-tutorial",
        },
    )

    assert response.status_code == 201
    assert response.json()["slug"] == "python-tutorial"


def test_create_duplicate_slug_auto_suffix(client, admin_user, login_user):
    login_user("test_admin")

    first = client.post(BASE_URL, json={"name": "Python"})
    second = client.post(BASE_URL, json={"name": "FastAPI", "slug": "python"})

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["slug"] == "python-2"


def test_create_duplicate_name(client, admin_user, login_user):
    login_user("test_admin")

    client.post(BASE_URL, json={"name": "Python"})
    response = client.post(BASE_URL, json={"name": "Python"})

    assert response.status_code == 409


def test_list_categories(client, admin_user, login_user):
    login_user("test_admin")

    client.post(BASE_URL, json={"name": "Python"})
    client.post(BASE_URL, json={"name": "FastAPI"})

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_category_by_id(client, admin_user, login_user):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.get(f"{BASE_URL}/{category_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Python"


def test_get_category_by_slug(client, admin_user, login_user):
    login_user("test_admin")

    client.post(BASE_URL, json={"name": "Python"})

    response = client.get(f"{BASE_URL}/slug/python")

    assert response.status_code == 200
    assert response.json()["name"] == "Python"


def test_get_nonexistent_category(client):
    response = client.get(f"{BASE_URL}/99999")
    assert response.status_code == 404


def test_update_category_name_regenerates_slug(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={"name": "FastAPI"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "FastAPI"
    assert response.json()["slug"] == "fastapi"


def test_update_description_keeps_slug(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={"description": "后端开发"},
    )

    assert response.status_code == 200
    assert response.json()["description"] == "后端开发"
    assert response.json()["slug"] == "python"


def test_update_category_custom_slug(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={"slug": "python-notes"},
    )

    assert response.status_code == 200
    assert response.json()["slug"] == "python-notes"


def test_update_category_clear_description(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(
        BASE_URL,
        json={"name": "Python", "description": "旧描述"},
    )
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={"description": None},
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_update_category_empty_data(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={},
    )

    assert response.status_code == 422


def test_update_category_name_to_null(
    client, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.patch(
        f"{BASE_URL}/{category_id}",
        json={"name": None},
    )

    assert response.status_code == 422


def test_delete_category(client, admin_user, login_user):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    response = client.delete(f"{BASE_URL}/{category_id}")

    assert response.status_code == 204

    query = client.get(f"{BASE_URL}/{category_id}")
    assert query.status_code == 404


def test_delete_category_keeps_article_and_sets_category_null(
    client, db, admin_user, login_user
):
    login_user("test_admin")

    created = client.post(BASE_URL, json={"name": "Python"})
    category_id = created.json()["id"]

    article = Article(
        title="Python 入门",
        slug="python-intro",
        content="Python 内容",
        author_id=admin_user.id,
        category_id=category_id,
    )

    db.add(article)
    db.commit()
    db.refresh(article)

    article_id = article.id

    response = client.delete(f"{BASE_URL}/{category_id}")

    assert response.status_code == 204

    db.expire_all()
    saved_article = db.get(Article, article_id)

    assert saved_article is not None
    assert saved_article.category_id is None


def test_delete_nonexistent_category(
    client, admin_user, login_user
):
    login_user("test_admin")

    response = client.delete(f"{BASE_URL}/99999")
    assert response.status_code == 404


def test_guest_can_list_categories(client):
    response = client.get(BASE_URL)
    assert response.status_code == 200


def test_guest_cannot_create_category(client):
    response = client.post(BASE_URL, json={"name": "Python"})
    assert response.status_code == 401


def test_normal_user_cannot_create_category(
    client, normal_user, login_user
):
    login_user("test_user")

    response = client.post(BASE_URL, json={"name": "Python"})
    assert response.status_code == 403


def test_normal_user_cannot_update_category(
    client, db, normal_user, login_user
):
    category = Category(name="Python", slug="python")
    db.add(category)
    db.commit()
    db.refresh(category)

    login_user("test_user")

    response = client.patch(
        f"{BASE_URL}/{category.id}",
        json={"name": "FastAPI"},
    )

    assert response.status_code == 403


def test_normal_user_cannot_delete_category(
    client, db, normal_user, login_user
):
    category = Category(name="Python", slug="python")
    db.add(category)
    db.commit()
    db.refresh(category)

    login_user("test_user")

    response = client.delete(f"{BASE_URL}/{category.id}")

    assert response.status_code == 403
