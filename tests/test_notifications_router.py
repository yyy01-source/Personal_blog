from app.modules.notifications.models import Notification


def create_test_notification(
    db,
    recipient,
    actor,
    article,
    is_read=False,
):
    """创建一条测试通知"""

    notification = Notification(
        recipient_user_id=recipient.id,
        actor_user_id=actor.id,
        article_id=article.id,
        is_read=is_read,
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


# ==================== GET：查询通知列表 ====================

def test_list_notifications(
    client,
    db,
    create_article,
    normal_user,
    admin_user,
    login_user,
):
    """管理员成功获取通知列表"""

    article = create_article()

    notification = create_test_notification(
        db=db,
        recipient=admin_user,
        actor=normal_user,
        article=article,
    )

    login_user(admin_user.username)

    response = client.get("/api/v1/notifications")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == notification.id
    assert data[0]["actor_user_id"] == normal_user.id
    assert data[0]["actor_nickname"] == normal_user.nickname
    assert data[0]["article_id"] == article.id
    assert data[0]["article_title"] == article.title
    assert data[0]["is_read"] is False


def test_list_notifications_empty(
    client, admin_user, login_user
):
    """没有通知时返回空列表"""

    login_user(admin_user.username)

    response = client.get("/api/v1/notifications")

    assert response.status_code == 200
    assert response.json() == []


def test_list_notifications_unauthorized(client):
    """未登录用户不能查询通知"""

    response = client.get("/api/v1/notifications")

    assert response.status_code == 401


def test_list_notifications_forbidden(
    client, normal_user, login_user
):
    """普通用户不能查询管理员通知"""

    login_user(normal_user.username)

    response = client.get("/api/v1/notifications")

    assert response.status_code == 403


# ==================== GET：查询未读数量 ====================

def test_get_unread_count(
    client,
    db,
    create_article,
    normal_user,
    admin_user,
    login_user,
):
    """管理员成功获取未读通知数量"""

    article = create_article()

    create_test_notification(
        db, admin_user, normal_user, article, is_read=False
    )
    create_test_notification(
        db, admin_user, normal_user, article, is_read=False
    )
    create_test_notification(
        db, admin_user, normal_user, article, is_read=True
    )

    login_user(admin_user.username)

    response = client.get(
        "/api/v1/notifications/unread-count"
    )

    assert response.status_code == 200
    assert response.json() == {"unread_count": 2}


def test_get_unread_count_empty(
    client, admin_user, login_user
):
    """没有通知时未读数量为零"""

    login_user(admin_user.username)

    response = client.get(
        "/api/v1/notifications/unread-count"
    )

    assert response.status_code == 200
    assert response.json() == {"unread_count": 0}


def test_get_unread_count_unauthorized(client):
    """未登录用户不能查询未读数量"""

    response = client.get(
        "/api/v1/notifications/unread-count"
    )

    assert response.status_code == 401


def test_get_unread_count_forbidden(
    client, normal_user, login_user
):
    """普通用户不能查询未读数量"""

    login_user(normal_user.username)

    response = client.get(
        "/api/v1/notifications/unread-count"
    )

    assert response.status_code == 403


# ==================== PATCH：标记通知已读 ====================

def test_mark_notification_as_read(
    client,
    db,
    create_article,
    normal_user,
    admin_user,
    login_user,
):
    """管理员成功标记通知为已读"""

    article = create_article()

    notification = create_test_notification(
        db=db,
        recipient=admin_user,
        actor=normal_user,
        article=article,
    )

    login_user(admin_user.username)

    response = client.patch(
        f"/api/v1/notifications/{notification.id}/read"
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": notification.id,
        "is_read": True,
    }

    db.refresh(notification)
    assert notification.is_read is True


def test_mark_notification_not_found(
    client, admin_user, login_user
):
    """标记不存在的通知时返回404"""

    login_user(admin_user.username)

    response = client.patch(
        "/api/v1/notifications/999/read"
    )

    assert response.status_code == 404


def test_mark_notification_of_another_user(
    client,
    db,
    create_article,
    normal_user,
    admin_user,
    login_user,
):
    """管理员不能操作不属于自己的通知"""

    article = create_article()

    notification = create_test_notification(
        db=db,
        recipient=normal_user,
        actor=admin_user,
        article=article,
    )

    login_user(admin_user.username)

    response = client.patch(
        f"/api/v1/notifications/{notification.id}/read"
    )

    assert response.status_code == 404


def test_mark_notification_unauthorized(client):
    """未登录用户不能标记通知"""

    response = client.patch(
        "/api/v1/notifications/1/read"
    )

    assert response.status_code == 401


def test_mark_notification_forbidden(
    client, normal_user, login_user
):
    """普通用户不能标记通知"""

    login_user(normal_user.username)

    response = client.patch(
        "/api/v1/notifications/1/read"
    )

    assert response.status_code == 403