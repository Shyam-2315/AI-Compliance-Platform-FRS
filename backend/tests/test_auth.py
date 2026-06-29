from datetime import UTC, datetime, timedelta

from conftest import APIClient

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models import MfaCode, User


def test_login_and_me(client: APIClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/auth/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "admin@example.com"
    assert data["is_admin"] is True


def test_login_rejects_bad_password(client: APIClient) -> None:
    response = client.post(
        "/api/auth/login",
        data={"username": "admin@example.com", "password": "wrong"},
    )

    assert response.status_code == 401


def test_login_without_mfa_returns_access_token(client: APIClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "mfa_enabled", False)

    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["requires_mfa"] is False


def test_login_with_mfa_enabled_returns_mfa_session(client: APIClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "mfa_enabled", True)
    monkeypatch.setattr(settings, "debug", True)

    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["requires_mfa"] is True
    assert data["access_token"] is None
    assert data["mfa_token"]
    assert len(data["debug_otp"]) == 6


def test_mfa_verify_rejects_invalid_code(client: APIClient, monkeypatch) -> None:
    login = _mfa_login(client, monkeypatch)

    response = client.post(
        "/api/auth/mfa/verify",
        json={"mfa_token": login["mfa_token"], "code": "000000"},
    )

    assert response.status_code == 401


def test_mfa_verify_rejects_expired_code(client: APIClient, monkeypatch) -> None:
    login = _mfa_login(client, monkeypatch)
    with client.app.state.testing_session_local() as db:
        code = db.query(MfaCode).order_by(MfaCode.id.desc()).first()
        code.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()

    response = client.post(
        "/api/auth/mfa/verify",
        json={"mfa_token": login["mfa_token"], "code": login["debug_otp"]},
    )

    assert response.status_code == 401


def test_mfa_resend_invalidates_old_code(client: APIClient, monkeypatch) -> None:
    login = _mfa_login(client, monkeypatch)
    resend = client.post("/api/auth/mfa/resend", json={"mfa_token": login["mfa_token"]})

    assert resend.status_code == 200
    resent = resend.json()
    assert resent["debug_otp"] != login["debug_otp"]

    old_response = client.post(
        "/api/auth/mfa/verify",
        json={"mfa_token": resent["mfa_token"], "code": login["debug_otp"]},
    )
    assert old_response.status_code == 401

    new_response = client.post(
        "/api/auth/mfa/verify",
        json={"mfa_token": resent["mfa_token"], "code": resent["debug_otp"]},
    )
    assert new_response.status_code == 200
    assert new_response.json()["access_token"]


def test_forgot_password_request_returns_debug_token(client: APIClient) -> None:
    response = client.post("/api/auth/forgot-password", json={"email": "admin@example.com"})

    assert response.status_code == 200
    assert response.json()["debug_reset_token"]


def test_debug_secrets_are_hidden_when_debug_disabled(client: APIClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "debug", False)
    monkeypatch.setattr(settings, "mfa_enabled", True)

    login = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )
    forgot = client.post("/api/auth/forgot-password", json={"email": "admin@example.com"})

    assert login.status_code == 200
    assert login.json()["debug_otp"] is None
    assert forgot.status_code == 200
    assert forgot.json()["debug_reset_token"] is None


def test_reset_password_success(client: APIClient) -> None:
    token = client.post(
        "/api/auth/forgot-password", json={"email": "admin@example.com"}
    ).json()["debug_reset_token"]

    response = client.post(
        "/api/auth/reset-password",
        json={
            "token": token,
            "new_password": "Newpass1!",
            "confirm_password": "Newpass1!",
        },
    )

    assert response.status_code == 200
    old_login = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Newpass1!"},
    )
    assert new_login.status_code == 200


def test_reset_password_rejects_used_token(client: APIClient) -> None:
    token = client.post(
        "/api/auth/forgot-password", json={"email": "admin@example.com"}
    ).json()["debug_reset_token"]
    payload = {"token": token, "new_password": "Newpass1!", "confirm_password": "Newpass1!"}

    assert client.post("/api/auth/reset-password", json=payload).status_code == 200
    assert client.post("/api/auth/reset-password", json=payload).status_code == 400


def test_reset_password_rejects_expired_token(client: APIClient) -> None:
    token = client.post(
        "/api/auth/forgot-password", json={"email": "admin@example.com"}
    ).json()["debug_reset_token"]
    from app.models import PasswordResetToken

    with client.app.state.testing_session_local() as db:
        reset = db.query(PasswordResetToken).order_by(PasswordResetToken.id.desc()).first()
        reset.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()

    response = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "Newpass1!", "confirm_password": "Newpass1!"},
    )

    assert response.status_code == 400


def test_change_password_success(client: APIClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/auth/change-password",
        headers=auth_headers,
        json={
            "current_password": "Admin123!",
            "new_password": "Changed1!",
            "confirm_password": "Changed1!",
        },
    )

    assert response.status_code == 200
    new_login = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Changed1!"},
    )
    assert new_login.status_code == 200


def test_first_time_password_setup(client: APIClient) -> None:
    with client.app.state.testing_session_local() as db:
        organization_id = (
            db.query(User).filter(User.email == "admin@example.com").one().organization_id
        )
        password_hash = get_password_hash("Temp123!")
        invited = User(
            organization_id=organization_id,
            first_name="Invited",
            last_name="User",
            email="invited@example.com",
            full_name="Invited User",
            password_hash=password_hash,
            hashed_password=password_hash,
            role="REVIEWER",
            status="ACTIVE",
            invitation_status="PENDING",
            is_first_login=True,
            is_active=True,
        )
        db.add(invited)
        db.commit()
        db.refresh(invited)
        token = create_access_token(invited.id)

    response = client.post(
        "/api/auth/first-time-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"new_password": "Welcome1!", "confirm_password": "Welcome1!"},
    )

    assert response.status_code == 200
    login = client.post(
        "/api/auth/login",
        json={"email": "invited@example.com", "password": "Welcome1!"},
    )
    assert login.status_code == 200
    with client.app.state.testing_session_local() as db:
        user = db.query(User).filter(User.email == "invited@example.com").one()
        assert user.is_first_login is False
        assert user.invitation_status == "ACCEPTED"


def _mfa_login(client: APIClient, monkeypatch) -> dict:
    monkeypatch.setattr(settings, "mfa_enabled", True)
    monkeypatch.setattr(settings, "debug", True)
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "Admin123!"},
    )
    assert response.status_code == 200
    return response.json()
