from sqlalchemy.orm import Session

from app.models import AuditLog, User


def write_audit_log(
    db: Session,
    user: User,
    action: str,
    entity_type: str,
    entity_id: int | str,
    details: str | None = None,
    module: str | None = None,
    ip_address: str | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            actor_user_id=user.id,
            actor_email=user.email,
            action=action,
            module=module or entity_type.upper(),
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=details,
            ip_address=ip_address,
        )
    )
