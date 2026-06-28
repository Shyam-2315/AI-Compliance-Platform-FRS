import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession, require_permission
from app.core.config import settings
from app.core.security import get_password_hash
from app.models import Role, User
from app.schemas.management import TeamUserRead, UserCreate, UserUpdate
from app.services.audit import write_audit_log
from app.services.notifications import create_notification

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get(
    "/users",
    response_model=list[TeamUserRead],
    dependencies=[Depends(require_permission("USERS", "VIEW"))],
)
async def list_users(db: DbSession, current_user: CurrentUser) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .options(selectinload(User.assigned_role))
            .where(User.organization_id == current_user.organization_id, User.status != "DELETED")
            .order_by(User.id)
        )
    )


@router.post(
    "/users",
    response_model=TeamUserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("USERS", "ADD"))],
)
async def create_user(payload: UserCreate, db: DbSession, current_user: CurrentUser) -> User:
    existing = db.scalar(select(User).where(User.email == str(payload.email)))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")
    role = _assignable_role_or_400(db, payload.role_id, current_user.organization_id)
    temp_password = _temporary_password()
    password_hash = get_password_hash(temp_password)
    user = User(
        organization_id=current_user.organization_id,
        role_id=role.id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=str(payload.email),
        contact_number=payload.contact_number,
        full_name=f"{payload.first_name} {payload.last_name}",
        password_hash=password_hash,
        hashed_password=password_hash,
        role=role.name,
        status="INACTIVE",
        invitation_status="PENDING",
        is_first_login=True,
        is_active=True,
    )
    db.add(user)
    db.flush()
    _log_invite(user.email, temp_password)
    write_audit_log(
        db,
        current_user,
        "user.invited",
        "user",
        user.id,
        details=f"Invited user {user.email}",
        module="USERS",
    )
    create_notification(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        title="Team user added",
        message=f"{user.email} was invited to the team.",
        type="TEAM_USER_ADDED",
    )
    db.commit()
    db.refresh(user)
    return user


@router.get(
    "/users/{user_id}",
    response_model=TeamUserRead,
    dependencies=[Depends(require_permission("USERS", "VIEW"))],
)
async def get_user(user_id: int, db: DbSession, current_user: CurrentUser) -> User:
    return _user_or_404(db, user_id, current_user.organization_id)


@router.patch(
    "/users/{user_id}",
    response_model=TeamUserRead,
    dependencies=[Depends(require_permission("USERS", "EDIT"))],
)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> User:
    user = _user_or_404(db, user_id, current_user.organization_id)
    data = payload.model_dump(exclude_unset=True)
    if "role_id" in data and data["role_id"] is not None:
        role = _assignable_role_or_400(db, data["role_id"], current_user.organization_id)
        user.role_id = role.id
        user.role = role.name
        data.pop("role_id")
    for key, value in data.items():
        setattr(user, key, value)
    if user.first_name or user.last_name:
        user.full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or user.email
    write_audit_log(db, current_user, "user.updated", "user", user.id, module="USERS")
    db.commit()
    db.refresh(user)
    return user


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("USERS", "DELETE"))],
)
async def delete_user(user_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    user = _user_or_404(db, user_id, current_user.organization_id)
    user.status = "DELETED"
    user.is_active = False
    write_audit_log(db, current_user, "user.deleted", "user", user.id, module="USERS")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/users/{user_id}/resend-invite",
    response_model=TeamUserRead,
    dependencies=[Depends(require_permission("USERS", "EDIT"))],
)
async def resend_user_invite(user_id: int, db: DbSession, current_user: CurrentUser) -> User:
    user = _user_or_404(db, user_id, current_user.organization_id)
    temp_password = _temporary_password()
    password_hash = get_password_hash(temp_password)
    user.password_hash = password_hash
    user.hashed_password = password_hash
    user.invitation_status = "PENDING"
    user.is_first_login = True
    _log_invite(user.email, temp_password)
    write_audit_log(db, current_user, "user.invite_resent", "user", user.id, module="USERS")
    db.commit()
    db.refresh(user)
    return user


def _user_or_404(db: DbSession, user_id: int, organization_id: int) -> User:
    user = db.scalar(
        select(User)
        .options(selectinload(User.assigned_role))
        .where(
            User.id == user_id, User.organization_id == organization_id, User.status != "DELETED"
        )
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def _assignable_role_or_400(db: DbSession, role_id: int, organization_id: int) -> Role:
    role = db.get(Role, role_id)
    if role is None or role.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Role is not assignable"
        )
    if role.organization_id not in {None, organization_id}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Role is not assignable"
        )
    return role


def _temporary_password() -> str:
    return f"Temp{secrets.randbelow(9000) + 1000}!"


def _log_invite(email: str, temp_password: str) -> None:
    if settings.debug or settings.environment.lower() in {"local", "development", "dev", "test"}:
        logger.warning("User invitation for %s temporary password: %s", email, temp_password)
