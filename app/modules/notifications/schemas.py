
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    """通知响应结构。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: int | None
    actor_nickname: str | None
    article_id: int
    article_title: str
    article_slug: str
    comment_id: int | None
    is_read: bool
    created_at: datetime



class UnreadCountResponse(BaseModel):
    """未读通知数量响应。"""

    unread_count: int


class NotificationReadResponse(BaseModel):
    """标记已读后的响应。"""

    id: int
    is_read: bool
