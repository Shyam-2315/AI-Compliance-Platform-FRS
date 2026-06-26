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
    from app.models import Organization, Rule, User
    from app.services.rule_engine import DEFAULT_RULES

    with SessionLocal() as db:
        organization = db.scalar(
            select(Organization).where(Organization.name == settings.seed_org_name)
        )
        if organization is None:
            organization = Organization(name=settings.seed_org_name)
            db.add(organization)
            db.flush()

        user = db.scalar(select(User).where(User.email == settings.seed_admin_email))
        if user is None:
            db.add(
                User(
                    organization_id=organization.id,
                    email=settings.seed_admin_email,
                    full_name="Admin User",
                    hashed_password=get_password_hash(settings.seed_admin_password),
                    is_admin=True,
                    is_active=True,
                )
            )

        existing_codes = set(db.scalars(select(Rule.code)).all())
        for rule in DEFAULT_RULES:
            if rule["code"] not in existing_codes:
                db.add(Rule(**rule, is_active=True))

        db.commit()
