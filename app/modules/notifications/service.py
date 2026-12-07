
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.notifications.models import Notification
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.schemas import (
    NotificationResponse,
    UnreadCountResponse,
    NotificationReadResponse,
)
from app.modules.users.models import User, UserRole


class NotificationService:
    """通知业务逻辑层。"""

    def __init__(self, session: Session):
        self.session = session
        self.repository = NotificationRepository(session)

    def create_comment_notification(
        self,
        comment,
        actor_user_id: int,
    ) -> Notification:
        """
        为管理员创建新评论通知。

        注意：这里只 flush，不 commit。
        由调用方统一管理事务。
        """
        admin_user_id = self.session.scalar(
            select(User.id).where(User.role == UserRole.ADMIN)
        )

        if admin_user_id is None:
            raise RuntimeError("管理员账户不存在，无法创建通知")

        notification = Notification(
            recipient_user_id=admin_user_id,
            actor_user_id=actor_user_id,
            article_id=comment.article_id,
            comment_id=comment.id,
            is_read=False,
        )

        return self.repository.create(notification)

    def list_notifications(
        self,
        recipient_user_id: int,
    ) -> list[NotificationResponse]:
        """获取指定管理员的通知列表。"""
        notifications = self.repository.get_all_by_recipient(
            recipient_user_id
        )

        return [
            NotificationResponse(
                id=item.id,
                actor_user_id=item.actor_user_id,
                actor_nickname=item.actor.nickname if item.actor else None,
                article_id=item.article_id,
                article_title=item.article.title,
                article_slug=item.article.slug,
                comment_id=item.comment_id,
                is_read=item.is_read,
                created_at=item.created_at,
            )
            for item in notifications
        ]

    def get_unread_count(
        self,
        recipient_user_id: int,
    ) -> UnreadCountResponse:
        """获取未读通知数量。"""
        count = self.repository.count_unread(recipient_user_id)

        return UnreadCountResponse(unread_count=count)

    def mark_as_read(
        self,
        notification_id: int,
        recipient_user_id: int,
    ) -> NotificationReadResponse:
        """将指定通知标记为已读。"""
        notification = self.repository.get_by_id_for_recipient(
            notification_id,
            recipient_user_id,
        )

        if notification is None:
            raise NotFoundError("通知不存在")

        try:
            if not notification.is_read:
                self.repository.mark_as_read(notification)
                self.session.commit()

            return NotificationReadResponse(
                id=notification.id,
                is_read=notification.is_read,
            )
        except Exception:
            self.session.rollback()
            raise
