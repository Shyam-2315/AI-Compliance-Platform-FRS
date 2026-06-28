import logging
import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, require_super_admin
from app.core.config import settings
from app.core.security import get_password_hash
from app.models import Organization, Role, User
from app.schemas.management import OrganizationCreate, OrganizationRead, OrganizationUpdate
from app.services.audit import write_audit_log
from app.services.notifications import create_notification

router = APIRouter(dependencies=[Depends(require_super_admin)])
logger = logging.getLogger(__name__)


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
    existing = db.scalar(select(Organization).where(Organization.email == str(payload.email)))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Organization email exists"
        )
    org = Organization(
        code=_organization_code(),
        name=payload.name,
        email=str(payload.email),
        contact_number=payload.contact_number,
        contact_person_first_name=payload.contact_person_first_name,
        contact_person_last_name=payload.contact_person_last_name,
        state=payload.state,
        city=payload.city,
        zip_code=payload.zip_code,
        address=payload.address,
        status="INACTIVE",
        invitation_status="PENDING",
    )
    db.add(org)
    db.flush()
    org_admin_role = db.scalar(
        select(Role).where(Role.organization_id.is_(None), Role.name == "ORG_ADMIN")
    )
    temp_password = _temporary_password()
    password_hash = get_password_hash(temp_password)
    admin_user = User(
        organization_id=org.id,
        role_id=org_admin_role.id if org_admin_role else None,
        first_name=payload.contact_person_first_name,
        last_name=payload.contact_person_last_name,
        email=str(payload.email),
        full_name=f"{payload.contact_person_first_name} {payload.contact_person_last_name}",
        password_hash=password_hash,
        hashed_password=password_hash,
        role="ORG_ADMIN",
        status="INACTIVE",
        invitation_status="PENDING",
        is_first_login=True,
        is_active=True,
    )
    db.add(admin_user)
    db.flush()
    _log_invite("Organization admin invitation", admin_user.email, temp_password)
    write_audit_log(
        db,
        current_user,
        "organization.created",
        "organization",
        org.id,
        details=f"Created organization {org.name}",
        module="ORGANIZATIONS",
    )
    create_notification(
        db,
        organization_id=org.id,
        user_id=admin_user.id,
        title="Organization created",
        message=f"{org.name} was created and an admin invitation is pending.",
        type="ORGANIZATION_CREATED",
    )
    db.commit()
    db.refresh(org)
    return org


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
        temp_password = _temporary_password()
        password_hash = get_password_hash(temp_password)
        admin.password_hash = password_hash
        admin.hashed_password = password_hash
        admin.invitation_status = "PENDING"
        admin.is_first_login = True
        _log_invite("Organization admin invite resent", admin.email, temp_password)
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


def _organization_code() -> str:
    return f"ORG-{uuid4().hex[:8].upper()}"


def _temporary_password() -> str:
    return f"Temp{secrets.randbelow(9000) + 1000}!"


def _log_invite(label: str, email: str, temp_password: str) -> None:
    if settings.debug or settings.environment.lower() in {"local", "development", "dev", "test"}:
        logger.warning("%s for %s temporary password: %s", label, email, temp_password)
