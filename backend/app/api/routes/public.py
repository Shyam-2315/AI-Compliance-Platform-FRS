from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import AuditLog, User
from app.schemas.management import (
    PublicOrganizationRegistrationCreate,
    PublicOrganizationRegistrationResponse,
)
from app.services.notifications import create_notification
from app.services.organization_registration import (
    create_pending_organization_with_admin,
    log_debug_secret,
)

router = APIRouter()


@router.post(
    "/organizations/register",
    response_model=PublicOrganizationRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_organization(
    payload: PublicOrganizationRegistrationCreate,
    db: DbSession,
) -> PublicOrganizationRegistrationResponse:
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
        "Public organization registration temporary password",
        registration.primary_admin.email,
        registration.temporary_password,
    )
    _notify_super_admins(
        db,
        organization_name=registration.organization.name,
        organization_id=registration.organization.id,
    )
    db.add(
        AuditLog(
            organization_id=registration.organization.id,
            actor_email=registration.primary_admin.email,
            action="organization.registration_submitted",
            module="ORGANIZATIONS",
            entity_type="organization",
            entity_id=str(registration.organization.id),
            details=(
                "Public organization registration submitted for "
                f"{registration.organization.name}"
            ),
        )
    )
    db.commit()

    return PublicOrganizationRegistrationResponse(
        organization_id=registration.organization.id,
        organization_name=registration.organization.name,
        status=registration.organization.status,
        invitation_status=registration.organization.invitation_status,
        message=(
            "Organization registration submitted successfully. "
            "An administrator invitation will be sent after review."
        ),
    )


def _notify_super_admins(db: DbSession, *, organization_name: str, organization_id: int) -> None:
    super_admins = list(
        db.scalars(
            select(User).where(
                User.role == "SUPER_ADMIN",
                User.is_active.is_(True),
                User.status != "DELETED",
            )
        )
    )
    if not super_admins:
        create_notification(
            db,
            organization_id=organization_id,
            title="Organization registration submitted",
            message=f"{organization_name} submitted a public organization registration request.",
            type="PUBLIC_ORGANIZATION_REGISTRATION",
        )
        return

    for super_admin in super_admins:
        create_notification(
            db,
            organization_id=super_admin.organization_id,
            user_id=super_admin.id,
            title="Organization registration submitted",
            message=f"{organization_name} submitted a public organization registration request.",
            type="PUBLIC_ORGANIZATION_REGISTRATION",
        )
