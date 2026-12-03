
def test_visitor_can_list_articles(client):
    """访客可以访问文章列表"""

    response = client.get("/api/v1/articles/")

    assert response.status_code == 200


def test_visitor_cannot_create_article(client):
    """访客不能创建文章"""

    response = client.post(
        "/api/v1/articles/",
        json={
            "title": "测试文章",
            "content": "测试正文",
        },
    )

    assert response.status_code == 401


def test_normal_user_cannot_create_article(
    client,
    normal_user,
    login_user,
):
    """普通用户不能创建文章"""

    login_user(normal_user.username)

    response = client.post(
        "/api/v1/articles/",
        json={
            "title": "测试文章",
            "content": "测试正文",
        },
    )

    assert response.status_code == 403


def test_admin_can_create_article(
    client,
    admin_user,
    login_user,
):
    """管理员可以创建文章"""

    login_user(admin_user.username)

    response = client.post(
        "/api/v1/articles/",
        json={
            "title": "测试文章",
            "content": "这是测试文章正文",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "测试文章"
    assert data["status"] == "draft"


def test_visitor_cannot_access_draft(
    client,
    admin_user,
    login_user,
):
    """访客不能查看草稿"""

    login_user(admin_user.username)

    create_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "草稿文章",
            "content": "草稿正文",
        },
    )

    article_id = create_response.json()["id"]

    # 退出管理员登录
    client.post("/api/v1/auth/logout")

    response = client.get(
        f"/api/v1/articles/{article_id}"
    )

    assert response.status_code == 404


def test_admin_article_lifecycle(
    client,
    admin_user,
    login_user,
):
    """管理员可以完成文章完整生命周期"""

    login_user(admin_user.username)

    # 创建
    create_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "生命周期测试",
            "content": "原始正文",
        },
    )

    assert create_response.status_code == 201

    article_id = create_response.json()["id"]

    # 修改
    update_response = client.put(
        f"/api/v1/articles/{article_id}",
        json={
            "title": "修改后的标题",
            "content": "修改后的正文",
        },
    )

    print("修改接口响应：", update_response.json())
    assert update_response.status_code == 200

    # 发布
    publish_response = client.post(
        f"/api/v1/articles/{article_id}/publish"
    )

    assert publish_response.status_code == 200
    assert publish_response.json()["status"] == "published"

    # 取消发布
    unpublish_response = client.post(
        f"/api/v1/articles/{article_id}/unpublish"
    )

    assert unpublish_response.status_code == 200
    assert unpublish_response.json()["status"] == "draft"

    # 删除
    delete_response = client.delete(
        f"/api/v1/articles/{article_id}"
    )

    assert delete_response.status_code == 204


def test_admin_article_tags_lifecycle(
    client,
    admin_user,
    login_user,
):
    """管理员可以创建文章并管理文章标签"""

    login_user(admin_user.username)

    # 创建两个标签
    tag1_response = client.post(
        "/api/v1/tags/",
        json={"name": "Python"},
    )
    assert tag1_response.status_code in (200, 201)
    tag1_id = tag1_response.json()["id"]

    tag2_response = client.post(
        "/api/v1/tags/",
        json={"name": "FastAPI"},
    )
    assert tag2_response.status_code in (200, 201)
    tag2_id = tag2_response.json()["id"]

    # 创建文章并关联两个标签
    create_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "标签关联测试",
            "content": "测试文章标签关联",
            "tag_ids": [tag1_id, tag2_id],
        },
    )

    assert create_response.status_code == 201
    article_id = create_response.json()["id"]

    assert {tag["id"] for tag in create_response.json()["tags"]} == {
        tag1_id,
        tag2_id,
    }

    # 修改标签：只保留 Python
    update_response = client.put(
        f"/api/v1/articles/{article_id}",
        json={"tag_ids": [tag1_id]},
    )

    assert update_response.status_code == 200
    assert [tag["id"] for tag in update_response.json()["tags"]] == [
        tag1_id
    ]

    # 查询文章详情
    detail_response = client.get(
        f"/api/v1/articles/{article_id}"
    )

    assert detail_response.status_code == 200
    assert [tag["id"] for tag in detail_response.json()["tags"]] == [
        tag1_id
    ]

    # 清空标签
    clear_response = client.put(
        f"/api/v1/articles/{article_id}",
        json={"tag_ids": []},
    )

    assert clear_response.status_code == 200
    assert clear_response.json()["tags"] == []



def test_update_article_rejects_null_tag_ids(
        client,
        admin_user,
        login_user,
):
    """修改文章时不允许 tag_ids 为 null"""
    login_user(admin_user.username)
    create_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "null 标签测试",
            "content": "测试正文",
        },
    )
    assert create_response.status_code == 201
    article_id = create_response.json()["id"]
    response = client.put(
        f"/api/v1/articles/{article_id}",
        json={"tag_ids": None},
    )
    assert response.status_code == 422


def test_admin_can_filter_articles_by_tag(
    client,
    admin_user,
    login_user,
):
    """管理员按标签查询文章，可以看到草稿和已发布文章"""

    login_user(admin_user.username)

    # 创建标签
    tag_response = client.post(
        "/api/v1/tags/",
        json={"name": "筛选测试"},
    )
    assert tag_response.status_code in (200, 201)
    tag_id = tag_response.json()["id"]

    # 创建草稿文章
    draft_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "筛选测试草稿",
            "content": "草稿正文",
            "tag_ids": [tag_id],
        },
    )
    assert draft_response.status_code == 201

    # 创建已发布文章
    published_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "筛选测试已发布文章",
            "content": "已发布正文",
            "tag_ids": [tag_id],
        },
    )
    assert published_response.status_code == 201

    published_id = published_response.json()["id"]

    publish_response = client.post(
        f"/api/v1/articles/{published_id}/publish"
    )
    assert publish_response.status_code == 200

    # 按标签查询
    response = client.get(
        f"/api/v1/articles/?tag_id={tag_id}"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert {
        article["title"] for article in data["items"]
    } == {
        "筛选测试草稿",
        "筛选测试已发布文章",
    }




def test_visitor_can_filter_articles_by_tag(
    client,
    admin_user,
    login_user,
):
    """游客按标签查询，只能看到已发布文章"""

    # 管理员创建标签和文章
    login_user(admin_user.username)

    tag_response = client.post(
        "/api/v1/tags/",
        json={"name": "游客筛选测试"},
    )
    assert tag_response.status_code in (200, 201)
    tag_id = tag_response.json()["id"]

    # 创建草稿
    draft_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "游客不可见草稿",
            "content": "草稿正文",
            "tag_ids": [tag_id],
        },
    )
    assert draft_response.status_code == 201

    # 创建并发布文章
    published_response = client.post(
        "/api/v1/articles/",
        json={
            "title": "游客可见文章",
            "content": "已发布正文",
            "tag_ids": [tag_id],
        },
    )
    assert published_response.status_code == 201

    article_id = published_response.json()["id"]

    publish_response = client.post(
        f"/api/v1/articles/{article_id}/publish"
    )
    assert publish_response.status_code == 200

    # 退出登录，模拟游客
    client.cookies.clear()

    # 游客按标签查询
    response = client.get(
        f"/api/v1/articles/?tag_id={tag_id}"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == "游客可见文章"




from app.modules.categories.schemas import CategoryCreate
from app.modules.categories.service import CategoryService
def test_admin_article_category_lifecycle(
    client, admin_user, login_user, db
):
    # 管理员登录
    login_user(admin_user.username)

    # 创建两个分类
    category_service = CategoryService(db)

    category1 = category_service.create_category(
        CategoryCreate(name="Python")
    )
    category2 = category_service.create_category(
        CategoryCreate(name="FastAPI")
    )

    # 创建文章，并指定第一个分类
    response = client.post(
        "/api/v1/articles/",
        json={
            "title": "Python 入门",
            "content": "Python 内容",
            "category_id": category1.id,
        },
    )

    assert response.status_code == 201

    article_id = response.json()["id"]

    assert response.json()["category_id"] == category1.id
    assert response.json()["category"]["id"] == category1.id

    # 查询文章详情，确认分类信息
    response = client.get(f"/api/v1/articles/{article_id}")

    assert response.status_code == 200
    assert response.json()["category"]["name"] == "Python"

    # 查询文章列表，确认分类信息
    response = client.get("/api/v1/articles/")

    assert response.status_code == 200

    article = next(
        item for item in response.json()["items"]
        if item["id"] == article_id
    )

    assert article["category_id"] == category1.id
    assert article["category"]["name"] == "Python"

    # 修改文章分类
    response = client.put(
        f"/api/v1/articles/{article_id}",
        json={"category_id": category2.id},
    )

    assert response.status_code == 200
    assert response.json()["category_id"] == category2.id
    assert response.json()["category"]["name"] == "FastAPI"

    # 主动清空文章分类
    response = client.put(
        f"/api/v1/articles/{article_id}",
        json={"category_id": None},
    )

    assert response.status_code == 200
    assert response.json()["category_id"] is None
    assert response.json()["category"] is None


def test_create_article_with_nonexistent_category(
    client, admin_user, login_user
):
    login_user(admin_user.username)

    response = client.post(
        "/api/v1/articles/",
        json={
            "title": "测试文章",
            "content": "测试内容",
            "category_id": 999999,
        },
    )

    assert response.status_code == 404