from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import Notification
from app.schemas.notification import MarkAllReadResponse, NotificationRead
from app.services.rbac import user_role_name

router = APIRouter()


@router.get(
    "",
    response_model=list[NotificationRead],
    dependencies=[Depends(require_permission("NOTIFICATIONS", "VIEW"))],
)
async def list_notifications(
    db: DbSession,
    current_user: CurrentUser,
    unread_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[Notification]:
    statement = select(Notification)
    if user_role_name(current_user) != "SUPER_ADMIN":
        statement = statement.where(
            (Notification.user_id == current_user.id)
            | (
                (Notification.user_id.is_(None))
                & (Notification.organization_id == current_user.organization_id)
            )
        )
    if unread_only:
        statement = statement.where(Notification.is_read.is_(False))
    statement = statement.order_by(Notification.created_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationRead,
    dependencies=[Depends(require_permission("NOTIFICATIONS", "VIEW"))],
)
async def mark_notification_read(
    notification_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Notification:
    notification = _notification_or_404(db, notification_id, current_user)
    notification.mark_read()
    db.commit()
    db.refresh(notification)
    return notification


@router.post(
    "/mark-all-read",
    response_model=MarkAllReadResponse,
    dependencies=[Depends(require_permission("NOTIFICATIONS", "VIEW"))],
)
async def mark_all_read(db: DbSession, current_user: CurrentUser) -> MarkAllReadResponse:
    notifications = list_notifications_for_user(db, current_user)
    updated = 0
    for notification in notifications:
        if not notification.is_read:
            notification.mark_read()
            updated += 1
    db.commit()
    return MarkAllReadResponse(updated=updated)


def list_notifications_for_user(db: DbSession, current_user) -> list[Notification]:
    statement = select(Notification).where(Notification.is_read.is_(False))
    if user_role_name(current_user) != "SUPER_ADMIN":
        statement = statement.where(
            (Notification.user_id == current_user.id)
            | (
                (Notification.user_id.is_(None))
                & (Notification.organization_id == current_user.organization_id)
            )
        )
    return list(db.scalars(statement))


def _notification_or_404(
    db: DbSession,
    notification_id: int,
    current_user,
) -> Notification:
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    if user_role_name(current_user) != "SUPER_ADMIN":
        visible = notification.user_id == current_user.id or (
            notification.user_id is None
            and notification.organization_id == current_user.organization_id
        )
        if not visible:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found",
            )
    return notification
