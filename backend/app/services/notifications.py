from sqlalchemy.orm import Session

from app.models import Notification, User


def create_notification(
    db: Session,
    *,
    title: str,
    message: str,
    type: str,
    organization_id: int | None = None,
    user_id: int | None = None,
) -> Notification:
    notification = Notification(
        organization_id=organization_id,
        user_id=user_id,
        title=title,
        message=message,
        type=type,
        is_read=False,
    )
    db.add(notification)
    return notification


def notify_user(
    db: Session,
    user: User,
    *,
    title: str,
    message: str,
    type: str,
) -> Notification:
    return create_notification(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        title=title,
        message=message,
        type=type,
    )
