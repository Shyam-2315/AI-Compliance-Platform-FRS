from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.api.deps import DbSession, require_permission
from app.models import Permission
from app.schemas.management import PermissionRead

router = APIRouter()


@router.get(
    "",
    response_model=list[PermissionRead],
    dependencies=[Depends(require_permission("ROLES", "VIEW"))],
)
async def list_permissions(db: DbSession) -> list[Permission]:
    return list(db.scalars(select(Permission).order_by(Permission.module, Permission.action)))
