from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession, require_permission
from app.repositories.providers import ProviderRepository
from app.schemas.provider import ProviderCreate, ProviderRead, ProviderUpdate
from app.services.audit import write_audit_log
from app.services.notifications import create_notification

router = APIRouter()


@router.get(
    "",
    response_model=list[ProviderRead],
    dependencies=[Depends(require_permission("PROVIDERS", "VIEW"))],
)
async def list_providers(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> list:
    return ProviderRepository(db).list(current_user.organization_id, skip=skip, limit=limit)


@router.post(
    "",
    response_model=ProviderRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("PROVIDERS", "ADD"))],
)
async def create_provider(
    payload: ProviderCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    provider = ProviderRepository(db).create(
        {**payload.model_dump(), "organization_id": current_user.organization_id}
    )
    write_audit_log(db, current_user, "provider.created", "provider", provider.id)
    create_notification(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        title="Provider added",
        message=f"Provider {provider.name} was added.",
        type="PROVIDER_ADDED",
    )
    db.commit()
    return provider


@router.get(
    "/{provider_id}",
    response_model=ProviderRead,
    dependencies=[Depends(require_permission("PROVIDERS", "VIEW"))],
)
async def get_provider(provider_id: int, db: DbSession, current_user: CurrentUser):
    provider = ProviderRepository(db).get(provider_id, current_user.organization_id)
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    return provider


@router.patch(
    "/{provider_id}",
    response_model=ProviderRead,
    dependencies=[Depends(require_permission("PROVIDERS", "EDIT"))],
)
async def update_provider(
    provider_id: int,
    payload: ProviderUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    repository = ProviderRepository(db)
    provider = repository.get(provider_id, current_user.organization_id)
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    provider = repository.update(provider, payload.model_dump(exclude_unset=True))
    write_audit_log(db, current_user, "provider.updated", "provider", provider.id)
    db.commit()
    return provider


@router.delete(
    "/{provider_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("PROVIDERS", "DELETE"))],
)
async def delete_provider(provider_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    repository = ProviderRepository(db)
    provider = repository.get(provider_id, current_user.organization_id)
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    repository.delete(provider)
    write_audit_log(db, current_user, "provider.deleted", "provider", provider_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
