from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import Role, User
from app.services.rbac import user_has_permission, user_role_name

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")
DbSession = Annotated[Session, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    user_id = decode_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.scalar(
        select(User)
        .options(selectinload(User.assigned_role).selectinload(Role.permissions))
        .where(User.id == int(user_id), User.is_active.is_(True))
    )
    if user is None or (
        user.status != "ACTIVE"
        and not (
            user.status == "INACTIVE"
            and user.is_first_login
            and user.invitation_status == "PENDING"
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_permission(module: str, action: str) -> Callable:
    async def dependency(current_user: CurrentUser) -> User:
        if not user_has_permission(current_user, module, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {module}.{action}",
            )
        return current_user

    return dependency


async def require_super_admin(current_user: CurrentUser) -> User:
    if user_role_name(current_user) != "SUPER_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin access required",
        )
    return current_user
