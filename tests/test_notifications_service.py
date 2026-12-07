import pytest

from app.core.exceptions import NotFoundError
from app.modules.comments.models import Comment
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import (
    NotificationReadResponse,
    NotificationResponse,
    UnreadCountResponse,
)
from app.modules.notifications.service import NotificationService


# ==================== 创建通知 ====================

def test_create_comment_notification(
    db, create_article, normal_user, admin_user
):
    """评论创建后，成功为管理员创建通知"""

    article = create_article()

    comment = Comment(
        content="这是一条测试评论",
        article_id=article.id,
        user_id=normal_user.id,
    )

    db.add(comment)
    db.flush()

    service = NotificationService(db)

    notification = service.create_comment_notification(
        comment=comment,
        actor_user_id=normal_user.id,
    )

    assert notification.id is not None
    assert notification.recipient_user_id == admin_user.id
    assert notification.actor_user_id == normal_user.id
    assert notification.article_id == article.id
    assert notification.comment_id == comment.id
    assert notification.is_read is False


def test_create_comment_notification_without_admin(
    db, create_article, normal_user
):
    """管理员账号不存在时，不能创建评论通知"""

    article = create_article()

    comment = Comment(
        content="测试评论",
        article_id=article.id,
        user_id=normal_user.id,
    )

    db.add(comment)
    db.flush()

    service = NotificationService(db)

    with pytest.raises(RuntimeError, match="管理员账户不存在"):
        service.create_comment_notification(
            comment=comment,
            actor_user_id=normal_user.id,
        )


# ==================== 查询通知 ====================

def test_list_notifications(
    db, create_article, normal_user, admin_user
):
    """成功获取管理员的通知列表"""

    article = create_article()

    notification = Notification(
        recipient_user_id=admin_user.id,
        actor_user_id=normal_user.id,
        article_id=article.id,
        is_read=False,
    )

    db.add(notification)
    db.commit()

    service = NotificationService(db)

    notifications = service.list_notifications(admin_user.id)

    assert len(notifications) == 1

    item = notifications[0]

    assert isinstance(item, NotificationResponse)
    assert item.id == notification.id
    assert item.actor_user_id == normal_user.id
    assert item.actor_nickname == normal_user.nickname
    assert item.article_id == article.id
    assert item.article_title == article.title
    assert item.is_read is False


def test_list_notifications_empty(db, admin_user):
    """没有通知时返回空列表"""

    service = NotificationService(db)

    notifications = service.list_notifications(admin_user.id)

    assert notifications == []


# ==================== 未读通知数量 ====================

def test_get_unread_count(
    db, create_article, normal_user, admin_user
):
    """成功统计未读通知数量"""

    article = create_article()

    db.add_all([
        Notification(
            recipient_user_id=admin_user.id,
            actor_user_id=normal_user.id,
            article_id=article.id,
            is_read=False,
        ),
        Notification(
            recipient_user_id=admin_user.id,
            actor_user_id=normal_user.id,
            article_id=article.id,
            is_read=False,
        ),
        Notification(
            recipient_user_id=admin_user.id,
            actor_user_id=normal_user.id,
            article_id=article.id,
            is_read=True,
        ),
    ])

    db.commit()

    service = NotificationService(db)

    result = service.get_unread_count(admin_user.id)

    assert isinstance(result, UnreadCountResponse)
    assert result.unread_count == 2


def test_get_unread_count_empty(db, admin_user):
    """没有通知时未读数量为零"""

    service = NotificationService(db)

    result = service.get_unread_count(admin_user.id)

    assert result.unread_count == 0


# ==================== 标记通知已读 ====================

def test_mark_notification_as_read(
    db, create_article, normal_user, admin_user
):
    """成功将未读通知标记为已读"""

    article = create_article()

    notification = Notification(
        recipient_user_id=admin_user.id,
        actor_user_id=normal_user.id,
        article_id=article.id,
        is_read=False,
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    service = NotificationService(db)

    result = service.mark_as_read(
        notification_id=notification.id,
        recipient_user_id=admin_user.id,
    )

    assert isinstance(result, NotificationReadResponse)
    assert result.id == notification.id
    assert result.is_read is True

    db.refresh(notification)
    assert notification.is_read is True


def test_mark_notification_already_read(
    db, create_article, normal_user, admin_user
):
    """已经读过的通知再次标记，不产生错误"""

    article = create_article()

    notification = Notification(
        recipient_user_id=admin_user.id,
        actor_user_id=normal_user.id,
        article_id=article.id,
        is_read=True,
    )

    db.add(notification)
    db.commit()

    service = NotificationService(db)

    result = service.mark_as_read(
        notification_id=notification.id,
        recipient_user_id=admin_user.id,
    )

    assert result.id == notification.id
    assert result.is_read is True


def test_mark_notification_not_found(db, admin_user):
    """标记不存在的通知时抛出异常"""

    service = NotificationService(db)

    with pytest.raises(NotFoundError, match="通知不存在"):
        service.mark_as_read(
            notification_id=999,
            recipient_user_id=admin_user.id,
        )


def test_mark_notification_of_another_user(
    db, create_article, normal_user, admin_user
):
    """不能标记其他用户收到的通知"""

    article = create_article()

    notification = Notification(
        recipient_user_id=normal_user.id,
        actor_user_id=admin_user.id,
        article_id=article.id,
        is_read=False,
    )

    db.add(notification)
    db.commit()

    service = NotificationService(db)

    with pytest.raises(NotFoundError, match="通知不存在"):
        service.mark_as_read(
            notification_id=notification.id,
            recipient_user_id=admin_user.id,
        )