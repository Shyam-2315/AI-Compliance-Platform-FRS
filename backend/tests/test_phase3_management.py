from conftest import APIClient

from app.core.security import create_access_token
from app.models import AuditLog, Notification, User


def _create_org(client: APIClient, headers: dict[str, str], name: str = "Beta Health") -> dict:
    response = client.post(
        "/api/admin/organizations",
        headers=headers,
        json={
            "name": name,
            "email": f"{name.lower().replace(' ', '.')}@example.com",
            "contact_number": "555-0100",
            "contact_person_first_name": "Olivia",
            "contact_person_last_name": "Admin",
            "state": "TX",
            "city": "Austin",
            "zip_code": "78701",
            "address": "1 Main Street",
        },
    )
    assert response.status_code == 201
    return response.json()


def _permission_ids(client: APIClient, headers: dict[str, str]) -> list[int]:
    response = client.get("/api/permissions", headers=headers)
    assert response.status_code == 200
    return [item["id"] for item in response.json() if item["module"] == "PROVIDERS"]


def _create_role(client: APIClient, headers: dict[str, str], name: str = "CUSTOM_ROLE") -> dict:
    response = client.post(
        "/api/roles",
        headers=headers,
        json={
            "name": name,
            "description": "Custom test role",
            "permission_ids": _permission_ids(client, headers),
        },
    )
    assert response.status_code == 201
    return response.json()


def test_super_admin_can_create_organization_and_org_admin_user(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    org = _create_org(client, auth_headers)

    assert org["code"].startswith("ORG-")
    assert org["status"] == "INACTIVE"
    assert org["invitation_status"] == "PENDING"
    with client.app.state.testing_session_local() as db:
        admin = db.query(User).filter(User.organization_id == org["id"]).one()
        assert admin.email == "beta.health@example.com"
        assert admin.role == "ORG_ADMIN"
        assert admin.is_first_login is True
        assert admin.invitation_status == "PENDING"


def test_public_registration_creates_pending_organization_admin_notification_and_audit(
    client: APIClient,
) -> None:
    response = client.post(
        "/api/public/organizations/register",
        json={
            "name": "Public Request Health",
            "email": "public-request@example.com",
            "contact_number": "555-0109",
            "contact_person_first_name": "Asha",
            "contact_person_last_name": "Hopkins",
            "state": "MD",
            "city": "Baltimore",
            "zip_code": "21201",
            "address": "100 Harbor Way",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["organization_name"] == "Public Request Health"
    assert payload["status"] == "INACTIVE"
    assert payload["invitation_status"] == "PENDING"
    assert "temporary_password" not in payload
    assert "token" not in payload

    with client.app.state.testing_session_local() as db:
        admin = db.query(User).filter(User.email == "public-request@example.com").one()
        assert admin.role == "ORG_ADMIN"
        assert admin.status == "INACTIVE"
        assert admin.is_first_login is True
        actions = {log.action for log in db.query(AuditLog).all()}
        assert "organization.registration_submitted" in actions
        notifications = db.query(Notification).all()
        assert any(item.type == "PUBLIC_ORGANIZATION_REGISTRATION" for item in notifications)


def test_public_registration_rejects_duplicate_organization_email(client: APIClient) -> None:
    payload = {
        "name": "Duplicate Email Health",
        "email": "duplicate-org@example.com",
        "contact_number": "555-0108",
        "contact_person_first_name": "Duplicate",
        "contact_person_last_name": "Admin",
        "state": "TX",
        "city": "Austin",
        "zip_code": "78701",
        "address": "1 Main Street",
    }

    first = client.post("/api/public/organizations/register", json=payload)
    duplicate = client.post(
        "/api/public/organizations/register",
        json={**payload, "name": "Duplicate Email Health Two"},
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert "Organization email exists" in duplicate.json()["detail"]


def test_role_creation_duplicate_rejection_and_assigned_role_delete_block(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    role = _create_role(client, auth_headers, "INTAKE_REVIEWER")
    duplicate = client.post(
        "/api/roles",
        headers=auth_headers,
        json={"name": "INTAKE_REVIEWER", "permission_ids": []},
    )
    assert duplicate.status_code == 409

    user_response = client.post(
        "/api/team/users",
        headers=auth_headers,
        json={
            "first_name": "Assigned",
            "last_name": "User",
            "email": "assigned@example.com",
            "role_id": role["id"],
        },
    )
    assert user_response.status_code == 201

    delete_response = client.delete(f"/api/roles/{role['id']}", headers=auth_headers)
    assert delete_response.status_code == 400
    assert "Assigned roles" in delete_response.json()["detail"]


def test_system_role_cannot_be_deleted(client: APIClient, auth_headers: dict[str, str]) -> None:
    roles = client.get("/api/roles", headers=auth_headers).json()
    super_admin_role = next(role for role in roles if role["name"] == "SUPER_ADMIN")

    response = client.delete(f"/api/roles/{super_admin_role['id']}", headers=auth_headers)

    assert response.status_code == 400


def test_org_admin_cannot_access_another_org_provider_patient_or_claim(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = client.post(
        "/api/providers",
        headers=auth_headers,
        json={
            "name": "Jane Clinician",
            "npi": "9988776655",
            "license_number": "TX-999",
            "license_state": "TX",
        },
    ).json()["id"]
    patient_id = client.post(
        "/api/patients",
        headers=auth_headers,
        json={
            "first_name": "Alex",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": "ORGISO-001",
        },
    ).json()["id"]
    claim_id = client.post(
        "/api/claims",
        headers=auth_headers,
        json={
            "provider_id": provider_id,
            "patient_id": patient_id,
            "claim_number": "ORGISO-CLM-001",
        },
    ).json()["id"]

    org = _create_org(client, auth_headers, "Other Health")
    with client.app.state.testing_session_local() as db:
        org_admin = db.query(User).filter(User.organization_id == org["id"]).one()
        org_admin_token = create_access_token(org_admin.id)
    org_headers = {"Authorization": f"Bearer {org_admin_token}"}

    assert client.get(f"/api/providers/{provider_id}", headers=org_headers).status_code == 404
    assert client.get(f"/api/patients/{patient_id}", headers=org_headers).status_code == 404
    assert client.get(f"/api/claims/{claim_id}", headers=org_headers).status_code == 404


def test_org_admin_can_manage_users_providers_patients_and_claims(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    org = _create_org(client, auth_headers, "Org Admin Ops")
    with client.app.state.testing_session_local() as db:
        org_admin = db.query(User).filter(User.organization_id == org["id"]).one()
        org_admin_token = create_access_token(org_admin.id)
    org_headers = {"Authorization": f"Bearer {org_admin_token}"}

    roles_response = client.get("/api/roles", headers=org_headers)
    assert roles_response.status_code == 200
    claim_analyst_role = next(
        role for role in roles_response.json() if role["name"] == "CLAIM_ANALYST"
    )

    user_response = client.post(
        "/api/team/users",
        headers=org_headers,
        json={
            "first_name": "Team",
            "last_name": "Member",
            "email": "team-member@example.com",
            "role_id": claim_analyst_role["id"],
        },
    )
    assert user_response.status_code == 201

    provider_response = client.post(
        "/api/providers",
        headers=org_headers,
        json={
            "name": "Org Admin Provider",
            "npi": "9191919191",
            "license_number": "LIC-9191",
            "license_type": "LICSW",
            "license_state": "TX",
        },
    )
    assert provider_response.status_code == 201
    provider_id = provider_response.json()["id"]

    patient_response = client.post(
        "/api/patients",
        headers=org_headers,
        json={
            "first_name": "Managed",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": "ORG-ADMIN-001",
        },
    )
    assert patient_response.status_code == 201
    patient_id = patient_response.json()["id"]

    claim_response = client.post(
        "/api/claims",
        headers=org_headers,
        json={
            "provider_id": provider_id,
            "patient_id": patient_id,
            "claim_number": "ORG-ADMIN-CLM-001",
        },
    )
    assert claim_response.status_code == 201


def test_audit_log_created_for_organization_user_and_role_actions(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    _create_org(client, auth_headers, "Audit Health")
    role = _create_role(client, auth_headers, "AUDIT_ROLE")
    user = client.post(
        "/api/team/users",
        headers=auth_headers,
        json={
            "first_name": "Audit",
            "last_name": "User",
            "email": "audit-user@example.com",
            "role_id": role["id"],
        },
    )
    assert user.status_code == 201

    with client.app.state.testing_session_local() as db:
        actions = {log.action for log in db.query(AuditLog).all()}
        assert "organization.created" in actions
        assert "role.created" in actions
        assert "user.invited" in actions
