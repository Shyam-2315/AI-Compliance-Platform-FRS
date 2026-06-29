from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, require_super_admin
from app.core.security import get_password_hash
from app.models import Organization, User
from app.schemas.management import OrganizationCreate, OrganizationRead, OrganizationUpdate
from app.services.audit import write_audit_log
from app.services.notifications import create_notification
from app.services.organization_registration import (
    create_pending_organization_with_admin,
    generate_temporary_password,
    log_debug_secret,
)

router = APIRouter(dependencies=[Depends(require_super_admin)])


@router.get("/organizations", response_model=list[OrganizationRead])
async def list_organizations(db: DbSession) -> list[Organization]:
    return list(
        db.scalars(
            select(Organization).where(Organization.status != "DELETED").order_by(Organization.id)
        )
    )


@router.post(
    "/organizations",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_organization(
    payload: OrganizationCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> Organization:
    try:
        registration = create_pending_organization_with_admin(
            db,
            name=payload.name,
            email=str(payload.email),
            contact_number=payload.contact_number,
            contact_person_first_name=payload.contact_person_first_name,
            contact_person_last_name=payload.contact_person_last_name,
            state=payload.state,
            city=payload.city,
            zip_code=payload.zip_code,
            address=payload.address,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    log_debug_secret(
        "Organization admin invitation temporary password",
        registration.primary_admin.email,
        registration.temporary_password,
    )
    write_audit_log(
        db,
        current_user,
        "organization.created",
        "organization",
        registration.organization.id,
        details=f"Created organization {registration.organization.name}",
        module="ORGANIZATIONS",
    )
    create_notification(
        db,
        organization_id=registration.organization.id,
        user_id=registration.primary_admin.id,
        title="Organization created",
        message=(
            f"{registration.organization.name} was created and an admin invitation is pending."
        ),
        type="ORGANIZATION_CREATED",
    )
    db.commit()
    db.refresh(registration.organization)
    return registration.organization


@router.get("/organizations/{organization_id}", response_model=OrganizationRead)
async def get_organization(organization_id: int, db: DbSession) -> Organization:
    org = _organization_or_404(db, organization_id)
    return org


@router.patch("/organizations/{organization_id}", response_model=OrganizationRead)
async def update_organization(
    organization_id: int,
    payload: OrganizationUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> Organization:
    org = _organization_or_404(db, organization_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(org, key, value)
    write_audit_log(
        db,
        current_user,
        "organization.updated",
        "organization",
        org.id,
        details=f"Updated organization {org.name}",
        module="ORGANIZATIONS",
    )
    db.commit()
    db.refresh(org)
    return org


@router.delete("/organizations/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(
    organization_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    org = _organization_or_404(db, organization_id)
    org.status = "DELETED"
    write_audit_log(
        db,
        current_user,
        "organization.deleted",
        "organization",
        org.id,
        details=f"Deleted organization {org.name}",
        module="ORGANIZATIONS",
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/organizations/{organization_id}/resend-invite", response_model=OrganizationRead)
async def resend_organization_invite(
    organization_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Organization:
    org = _organization_or_404(db, organization_id)
    org.invitation_status = "PENDING"
    admin = db.scalar(select(User).where(User.organization_id == org.id, User.role == "ORG_ADMIN"))
    if admin:
        temp_password = generate_temporary_password()
        password_hash = get_password_hash(temp_password)
        admin.password_hash = password_hash
        admin.hashed_password = password_hash
        admin.invitation_status = "PENDING"
        admin.is_first_login = True
        log_debug_secret(
            "Organization admin invite resent temporary password",
            admin.email,
            temp_password,
        )
    write_audit_log(
        db,
        current_user,
        "organization.invite_resent",
        "organization",
        org.id,
        details=f"Resent invite for {org.name}",
        module="ORGANIZATIONS",
    )
    db.commit()
    db.refresh(org)
    return org


def _organization_or_404(db: DbSession, organization_id: int) -> Organization:
    org = db.get(Organization, organization_id)
    if org is None or org.status == "DELETED":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return org
