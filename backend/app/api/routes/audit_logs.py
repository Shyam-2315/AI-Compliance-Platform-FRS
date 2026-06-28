import csv
from datetime import datetime
from io import StringIO

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import or_, select

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import AuditLog
from app.schemas.management import AuditLogRead
from app.services.rbac import user_role_name

router = APIRouter()


@router.get(
    "",
    response_model=list[AuditLogRead],
    dependencies=[Depends(require_permission("AUDIT_LOGS", "VIEW"))],
)
async def list_audit_logs(
    db: DbSession,
    current_user: CurrentUser,
    search: str | None = None,
    module: str | None = None,
    action: str | None = None,
    user: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    organization_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[AuditLog]:
    statement = _audit_statement(
        current_user, search, module, action, user, date_from, date_to, organization_id
    )
    statement = statement.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(statement))


@router.get(
    "/export.csv",
    dependencies=[Depends(require_permission("AUDIT_LOGS", "VIEW"))],
)
async def export_audit_logs(
    db: DbSession,
    current_user: CurrentUser,
    search: str | None = None,
    module: str | None = None,
    action: str | None = None,
    user: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    organization_id: int | None = None,
) -> Response:
    statement = _audit_statement(
        current_user, search, module, action, user, date_from, date_to, organization_id
    ).order_by(AuditLog.created_at.desc())
    logs = list(db.scalars(statement))
    output = StringIO()
    fieldnames = [
        "created_at",
        "actor_email",
        "action",
        "module",
        "entity_type",
        "entity_id",
        "ip_address",
        "details",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for log in logs:
        writer.writerow({field: getattr(log, field) for field in fieldnames})
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="audit_logs.csv"'},
    )


def _audit_statement(
    current_user,
    search: str | None,
    module: str | None,
    action: str | None,
    user: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    organization_id: int | None,
):
    statement = select(AuditLog)
    if user_role_name(current_user) == "SUPER_ADMIN":
        if organization_id is not None:
            statement = statement.where(AuditLog.organization_id == organization_id)
    else:
        statement = statement.where(AuditLog.organization_id == current_user.organization_id)
    if search:
        like = f"%{search}%"
        statement = statement.where(
            or_(
                AuditLog.action.ilike(like),
                AuditLog.details.ilike(like),
                AuditLog.actor_email.ilike(like),
                AuditLog.module.ilike(like),
            )
        )
    if module:
        statement = statement.where(AuditLog.module == module.upper())
    if action:
        statement = statement.where(AuditLog.action == action)
    if user:
        statement = statement.where(AuditLog.actor_email.ilike(f"%{user}%"))
    if date_from:
        statement = statement.where(AuditLog.created_at >= date_from)
    if date_to:
        statement = statement.where(AuditLog.created_at <= date_to)
    return statement
