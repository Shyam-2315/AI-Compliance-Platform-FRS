from datetime import datetime

from pydantic import BaseModel

from app.schemas.base import TimestampedSchema


class NotificationRead(TimestampedSchema):
    id: int
    organization_id: int | None = None
    user_id: int | None = None
    title: str
    message: str
    type: str
    is_read: bool
    read_at: datetime | None = None


class MarkAllReadResponse(BaseModel):
    updated: int
