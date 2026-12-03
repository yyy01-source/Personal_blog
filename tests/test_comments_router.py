
from app.modules.articles.models import ArticleStatus


def post_comment(client, url: str, content: str):
    """获取加法验证码并提交评论"""

    # 获取验证码
    captcha_response = client.get("/api/v1/comments/captcha")
    assert captcha_response.status_code == 200

    captcha_data = captcha_response.json()

    # 解析加法题，例如：12 + 8 = ?
    question = captcha_data["question"]
    a, b = question.split("=")[0].split("+")

    answer = int(a.strip()) + int(b.strip())

    # 提交评论
    return client.post(
        url,
        json={
            "content": content,
            "captcha_id": captcha_data["captcha_id"],
            "captcha_answer": str(answer),
        },
    )


# ==================== GET：查询文章评论 ====================

def test_list_comments(client, create_article, normal_user, login_user, admin_user):
    """公开查询文章评论列表"""

    article = create_article()

    # 登录并发表评论
    login_user(normal_user.username)

    create_response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "这是一条测试评论",
    )

    assert create_response.status_code == 201

    # 退出登录，验证匿名用户也能查询
    client.cookies.clear()

    response = client.get(
        f"/api/v1/articles/{article.id}/comments"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["content"] == "这是一条测试评论"
    assert response.json()[0]["article_id"] == article.id
    assert response.json()[0]["user"]["nickname"] == normal_user.nickname


def test_list_comments_empty(client, create_article):
    """文章没有评论时返回空列表"""

    article = create_article()

    response = client.get(
        f"/api/v1/articles/{article.id}/comments"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_comments_article_not_found(client):
    """查询不存在文章的评论"""

    response = client.get(
        "/api/v1/articles/999/comments"
    )

    assert response.status_code == 404


def test_list_comments_draft_article(client, create_article):
    """匿名用户不能查看草稿文章的评论"""

    article = create_article(
        title="草稿文章",
        status=ArticleStatus.DRAFT,
    )

    response = client.get(
        f"/api/v1/articles/{article.id}/comments"
    )

    assert response.status_code == 404


# ==================== POST：发表评论 ====================

def test_create_comment(client, create_article, normal_user, login_user, admin_user):
    """登录用户成功发表评论"""

    article = create_article()

    login_user(normal_user.username)

    response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "这是一条测试评论",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["content"] == "这是一条测试评论"
    assert data["article_id"] == article.id
    assert data["user"]["nickname"] == normal_user.nickname


def test_create_comment_unauthorized(client, create_article):
    """未登录用户不能发表评论"""

    article = create_article()

    response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "这是一条测试评论",
    )

    assert response.status_code == 401


def test_create_comment_article_not_found(
    client, normal_user, login_user
):
    """不能对不存在的文章发表评论"""

    login_user(normal_user.username)

    response = post_comment(
        client,
        "/api/v1/articles/999/comments",
        "这是一条测试评论",
    )

    assert response.status_code == 404


def test_create_comment_article_not_published(
    client, create_article, normal_user, login_user
):
    """不能对草稿文章发表评论"""

    article = create_article(
        title="草稿文章",
        status=ArticleStatus.DRAFT,
    )

    login_user(normal_user.username)

    response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "这是一条测试评论",
    )

    assert response.status_code == 400


# ==================== DELETE：删除评论 ====================

def test_delete_comment_by_author(
    client, create_article, normal_user, login_user, admin_user
):
    """普通用户成功删除自己的评论"""

    article = create_article()

    login_user(normal_user.username)

    # 先发表评论
    create_response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "待删除的评论",
    )

    assert create_response.status_code == 201

    comment_id = create_response.json()["id"]

    # 删除自己的评论
    response = client.delete(
        f"/api/v1/comments/{comment_id}"
    )

    assert response.status_code == 204
    assert response.content == b""


def test_delete_comment_by_admin(
    client, create_article, normal_user, admin_user, login_user
):
    """管理员可以删除其他用户的评论"""

    article = create_article()

    # 普通用户发表评论
    login_user(normal_user.username)

    create_response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "管理员要删除的评论",
    )

    assert create_response.status_code == 201

    comment_id = create_response.json()["id"]

    # 管理员登录
    login_user(admin_user.username)

    response = client.delete(
        f"/api/v1/comments/{comment_id}"
    )

    assert response.status_code == 204


def test_delete_comment_without_permission(
    client, create_article, normal_user, create_user, login_user, admin_user
):
    """普通用户不能删除其他用户的评论"""

    article = create_article()
    other_user = create_user("other_user")

    # 评论作者发表评论
    login_user(normal_user.username)

    create_response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "其他用户的评论",
    )

    assert create_response.status_code == 201

    comment_id = create_response.json()["id"]

    # 另一个普通用户尝试删除
    login_user(other_user.username)

    response = client.delete(
        f"/api/v1/comments/{comment_id}"
    )

    assert response.status_code == 403


def test_delete_comment_unauthorized(
    client, create_article, normal_user, login_user, admin_user
):
    """未登录用户不能删除评论"""

    article = create_article()

    login_user(normal_user.username)

    create_response = post_comment(
        client,
        f"/api/v1/articles/{article.id}/comments",
        "待删除的评论",
    )

    assert create_response.status_code == 201

    comment_id = create_response.json()["id"]

    # 退出登录
    client.cookies.clear()

    response = client.delete(
        f"/api/v1/comments/{comment_id}"
    )

    assert response.status_code == 401


def test_delete_comment_not_found(
    client, normal_user, login_user
):
    """删除不存在的评论"""

    login_user(normal_user.username)

    response = client.delete(
        "/api/v1/comments/999"
    )

    assert response.status_code == 404
