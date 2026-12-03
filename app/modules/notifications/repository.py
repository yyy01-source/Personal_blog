
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.notifications.models import Notification


class NotificationRepository:
    """通知数据访问层。"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, notification: Notification) -> Notification:
        """创建通知，但不提交事务。"""
        self.session.add(notification)
        self.session.flush()
        return notification

    def get_by_id_for_recipient(
        self,
        notification_id: int,
        recipient_user_id: int,
    ) -> Notification | None:
        """查询指定管理员收到的某条通知。"""
        stmt = (
            select(Notification)
            .where(
                Notification.id == notification_id,
                Notification.recipient_user_id == recipient_user_id,
            )
        )
        return self.session.scalar(stmt)

    def get_all_by_recipient(
        self,
        recipient_user_id: int,
    ) -> list[Notification]:
        """查询指定用户收到的所有通知，最新通知排在前面。"""
        stmt = (
            select(Notification)
            .options(
                joinedload(Notification.actor),
                joinedload(Notification.article),
            )
            .where(Notification.recipient_user_id == recipient_user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
        )
        return list(self.session.scalars(stmt).unique().all())

    def count_unread(self, recipient_user_id: int) -> int:
        """统计指定用户的未读通知数量。"""
        stmt = (
            select(func.count(Notification.id))
            .where(
                Notification.recipient_user_id == recipient_user_id,
                Notification.is_read.is_(False),
            )
        )
        return self.session.scalar(stmt) or 0

    def mark_as_read(self, notification: Notification) -> Notification:
        """将通知标记为已读，但不提交事务。"""
        notification.is_read = True
        self.session.flush()
        return notification
