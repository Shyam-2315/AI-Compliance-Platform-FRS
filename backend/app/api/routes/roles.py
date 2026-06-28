from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import Permission, Role, User
from app.schemas.management import RoleCreate, RoleRead, RoleUpdate
from app.services.audit import write_audit_log
from app.services.rbac import user_role_name

router = APIRouter()


@router.get(
    "", response_model=list[RoleRead], dependencies=[Depends(require_permission("ROLES", "VIEW"))]
)
async def list_roles(db: DbSession, current_user: CurrentUser) -> list[Role]:
    return list(
        db.scalars(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(
                Role.status != "DELETED",
                Role.organization_id.in_([current_user.organization_id])
                | Role.organization_id.is_(None),
            )
            .order_by(Role.is_system_role.desc(), Role.name)
        )
    )


@router.post(
    "",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("ROLES", "ADD"))],
)
async def create_role(payload: RoleCreate, db: DbSession, current_user: CurrentUser) -> Role:
    organization_id = (
        None if user_role_name(current_user) == "SUPER_ADMIN" else current_user.organization_id
    )
    duplicate = db.scalar(
        select(Role).where(Role.organization_id == organization_id, Role.name == payload.name)
    )
    if duplicate is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role name already exists")
    permissions = _permissions_or_400(db, payload.permission_ids)
    role = Role(
        organization_id=organization_id,
        name=payload.name,
        description=payload.description,
        status="ACTIVE",
        is_system_role=False,
        permissions=permissions,
    )
    db.add(role)
    db.flush()
    write_audit_log(db, current_user, "role.created", "role", role.id, module="ROLES")
    db.commit()
    db.refresh(role)
    return role


@router.get(
    "/{role_id}",
    response_model=RoleRead,
    dependencies=[Depends(require_permission("ROLES", "VIEW"))],
)
async def get_role(role_id: int, db: DbSession, current_user: CurrentUser) -> Role:
    return _role_or_404(db, role_id, current_user)


@router.patch(
    "/{role_id}",
    response_model=RoleRead,
    dependencies=[Depends(require_permission("ROLES", "EDIT"))],
)
async def update_role(
    role_id: int,
    payload: RoleUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> Role:
    role = _role_or_404(db, role_id, current_user)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] != role.name:
        duplicate = db.scalar(
            select(Role).where(
                Role.organization_id == role.organization_id, Role.name == data["name"]
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Role name already exists"
            )
    permission_ids = data.pop("permission_ids", None)
    for key, value in data.items():
        setattr(role, key, value)
    if permission_ids is not None:
        role.permissions = _permissions_or_400(db, permission_ids)
    write_audit_log(db, current_user, "role.updated", "role", role.id, module="ROLES")
    db.commit()
    db.refresh(role)
    return role


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("ROLES", "DELETE"))],
)
async def delete_role(role_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    role = _role_or_404(db, role_id, current_user)
    if role.is_system_role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="System roles cannot be deleted"
        )
    assigned_count = db.scalar(select(func.count(User.id)).where(User.role_id == role.id))
    if assigned_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Assigned roles cannot be deleted"
        )
    role.status = "DELETED"
    write_audit_log(db, current_user, "role.deleted", "role", role.id, module="ROLES")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _role_or_404(db: DbSession, role_id: int, current_user: User) -> Role:
    role = db.scalar(select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id))
    if role is None or role.status == "DELETED":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    if user_role_name(current_user) != "SUPER_ADMIN" and role.organization_id not in {
        None,
        current_user.organization_id,
    }:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return role


def _permissions_or_400(db: DbSession, permission_ids: list[int]) -> list[Permission]:
    if not permission_ids:
        return []
    permissions = list(
        db.scalars(select(Permission).where(Permission.id.in_(permission_ids))).all()
    )
    if len(permissions) != len(set(permission_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid permission")
    return permissions
