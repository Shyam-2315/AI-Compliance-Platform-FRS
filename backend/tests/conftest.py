import asyncio
import os
from collections.abc import AsyncGenerator, Generator

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["AUTO_CREATE_TABLES"] = "false"
os.environ["DATABASE_URL"] = "sqlite+pysqlite://"
os.environ["JWT_SECRET_KEY"] = "test-secret"
os.environ["MFA_ENABLED"] = "false"

from app.core.config import settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Organization, Role, Rule, User  # noqa: E402
from app.services.rbac import ensure_rbac_seed_data  # noqa: E402
from app.services.rule_engine import DEFAULT_RULES  # noqa: E402


class APIClient:
    def __init__(self, app):
        self.app = app

    async def _request(self, method: str, url: str, **kwargs) -> httpx.Response:
        transport = httpx.ASGITransport(app=self.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.request(method, url, **kwargs)

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        return asyncio.run(self._request(method, url, **kwargs))

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client(tmp_path) -> Generator[APIClient, None, None]:
    settings.upload_dir_raw = str(tmp_path / "uploads")
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)

    with testing_session_local() as db:
        ensure_rbac_seed_data(db)
        organization = Organization(name="Test Health")
        db.add(organization)
        db.flush()
        super_admin_role = db.scalar(
            select(Role).where(Role.organization_id.is_(None), Role.name == "SUPER_ADMIN")
        )
        password_hash = get_password_hash("Admin123!")
        db.add(
            User(
                organization_id=organization.id,
                role_id=super_admin_role.id if super_admin_role else None,
                email="admin@example.com",
                first_name="Admin",
                last_name="User",
                full_name="Admin User",
                password_hash=password_hash,
                hashed_password=password_hash,
                role="SUPER_ADMIN",
                is_admin=True,
                is_active=True,
            )
        )
        for rule in DEFAULT_RULES:
            db.add(Rule(**rule, is_active=True))
        db.commit()

    async def override_get_db() -> AsyncGenerator[Session, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.state.testing_session_local = testing_session_local
    app.dependency_overrides[get_db] = override_get_db
    yield APIClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client: APIClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        data={"username": "admin@example.com", "password": "Admin123!"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
