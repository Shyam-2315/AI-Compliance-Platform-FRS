from collections.abc import AsyncGenerator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


async def get_db() -> AsyncGenerator[Session, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_database() -> None:
    from app.core.security import get_password_hash
    from app.models import BhsMatrixRecord, CptCredentialMapping, Organization, Role, Rule, User
    from app.services.rbac import ensure_rbac_seed_data
    from app.services.rule_engine import DEFAULT_RULES

    with SessionLocal() as db:
        ensure_rbac_seed_data(db)
        organization = db.scalar(
            select(Organization).where(Organization.name == settings.seed_org_name)
        )
        if organization is None:
            organization = Organization(
                code="SEED-ORG",
                name=settings.seed_org_name,
                status="ACTIVE",
                invitation_status="ACCEPTED",
            )
            db.add(organization)
            db.flush()

        super_admin_role = db.scalar(
            select(Role).where(Role.organization_id.is_(None), Role.name == "SUPER_ADMIN")
        )
        user = db.scalar(select(User).where(User.email == settings.seed_admin_email))
        if user is None:
            password_hash = get_password_hash(settings.seed_admin_password)
            db.add(
                User(
                    organization_id=organization.id,
                    role_id=super_admin_role.id if super_admin_role else None,
                    email=settings.seed_admin_email,
                    first_name="Admin",
                    last_name="User",
                    full_name="Admin User",
                    password_hash=password_hash,
                    hashed_password=password_hash,
                    role="SUPER_ADMIN",
                    status="ACTIVE",
                    invitation_status="ACCEPTED",
                    is_admin=True,
                    is_active=True,
                )
            )
        else:
            if super_admin_role and user.role_id is None:
                user.role_id = super_admin_role.id
            if user.role != "SUPER_ADMIN":
                user.role = "SUPER_ADMIN"

        existing_codes = set(db.scalars(select(Rule.code)).all())
        for rule in DEFAULT_RULES:
            if rule["code"] not in existing_codes:
                db.add(Rule(**rule, is_active=True))

        if not db.scalar(select(BhsMatrixRecord).where(BhsMatrixRecord.bhs_id == "BHS-DEMO-90834")):
            db.add(
                BhsMatrixRecord(
                    bhs_id="BHS-DEMO-90834",
                    service_category="Behavioral Health",
                    service="Individual psychotherapy",
                    proc_code="90834",
                    allowed_places_of_service="11",
                    icd10="F41.1",
                    status="ACTIVE",
                )
            )
        for cpt_code in ["90834", "90837"]:
            if not db.scalar(
                select(CptCredentialMapping).where(
                    CptCredentialMapping.license == "LICSW",
                    CptCredentialMapping.cpt_code == cpt_code,
                )
            ):
                db.add(
                    CptCredentialMapping(
                        license="LICSW",
                        cpt_code=cpt_code,
                        service_description="Behavioral health psychotherapy",
                        status="ACTIVE",
                    )
                )

        db.commit()
