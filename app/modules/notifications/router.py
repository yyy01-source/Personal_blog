
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_admin_user
from app.modules.notifications.schemas import (
    NotificationResponse,
    UnreadCountResponse,
    NotificationReadResponse,
)
from app.modules.notifications.service import NotificationService
from app.modules.users.models import User


router = APIRouter(
    prefix="/notifications",
    tags=["通知管理"],
)


@router.get(
    "",
    response_model=list[NotificationResponse],
    summary="获取通知列表",
)
def list_notifications(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    service = NotificationService(db)

    return service.list_notifications(current_admin.id)


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="获取未读通知数量",
)
def get_unread_count(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    service = NotificationService(db)

    return service.get_unread_count(current_admin.id)


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationReadResponse,
    summary="标记通知为已读",
)
def mark_notification_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    service = NotificationService(db)

    try:
        return service.mark_as_read(
            notification_id=notification_id,
            recipient_user_id=current_admin.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
