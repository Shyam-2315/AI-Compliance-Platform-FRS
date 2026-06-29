import logging
import secrets
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models import Organization, Role, User

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RegisteredOrganization:
    organization: Organization
    primary_admin: User
    temporary_password: str


def create_pending_organization_with_admin(
    db: Session,
    *,
    name: str,
    email: str,
    contact_number: str | None,
    contact_person_first_name: str,
    contact_person_last_name: str,
    state: str | None,
    city: str | None,
    zip_code: str | None,
    address: str | None,
) -> RegisteredOrganization:
    normalized_email = email.strip().lower()
    existing_org = db.scalar(
        select(Organization).where(func.lower(Organization.email) == normalized_email)
    )
    if existing_org is not None:
        raise ValueError("Organization email exists")

    existing_user = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if existing_user is not None:
        raise ValueError("Organization admin email already exists")

    organization = Organization(
        code=_organization_code(),
        name=name,
        email=normalized_email,
        contact_number=contact_number,
        contact_person_first_name=contact_person_first_name,
        contact_person_last_name=contact_person_last_name,
        state=state,
        city=city,
        zip_code=zip_code,
        address=address,
        status="INACTIVE",
        invitation_status="PENDING",
    )
    db.add(organization)
    db.flush()

    org_admin_role = db.scalar(
        select(Role).where(Role.organization_id.is_(None), Role.name == "ORG_ADMIN")
    )
    temporary_password = generate_temporary_password()
    password_hash = get_password_hash(temporary_password)
    primary_admin = User(
        organization_id=organization.id,
        role_id=org_admin_role.id if org_admin_role else None,
        first_name=contact_person_first_name,
        last_name=contact_person_last_name,
        email=normalized_email,
        contact_number=contact_number,
        full_name=f"{contact_person_first_name} {contact_person_last_name}",
        password_hash=password_hash,
        hashed_password=password_hash,
        role="ORG_ADMIN",
        status="INACTIVE",
        invitation_status="PENDING",
        is_first_login=True,
        is_active=True,
    )
    db.add(primary_admin)
    db.flush()

    return RegisteredOrganization(
        organization=organization,
        primary_admin=primary_admin,
        temporary_password=temporary_password,
    )


def log_debug_secret(label: str, email: str, secret: str) -> None:
    if settings.debug:
        logger.warning("%s for %s: %s", label, email, secret)


def _organization_code() -> str:
    return f"ORG-{uuid4().hex[:8].upper()}"


def generate_temporary_password() -> str:
    return f"Temp{secrets.randbelow(9000) + 1000}!"
