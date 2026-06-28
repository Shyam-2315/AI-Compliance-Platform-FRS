from conftest import APIClient

from app.core.security import create_access_token, get_password_hash
from app.models import Permission, Role, User

NOTE = b"""
Treatment Plan
Progress Note
DLA-20 Assessment
Diagnosis Code: F41.1
CPT Code: 90834
Place of Service: 11
Duration: 45 minutes
Provider Signature: Clinician, LICSW
"""


def _provider(
    client: APIClient,
    headers: dict[str, str],
    *,
    npi: str,
    license_type: str | None = "LICSW",
) -> int:
    response = client.post(
        "/api/providers",
        headers=headers,
        json={
            "name": f"Provider {npi}",
            "npi": npi,
            "license_number": f"LIC-{npi}",
            "license_type": license_type,
            "license_state": "ZZ",
            "specialty": "Behavioral Health",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _ensure_cpt_mapping(client: APIClient, headers: dict[str, str]) -> None:
    response = client.post(
        "/api/masters/cpt-credentials",
        headers=headers,
        json={
            "license": "LICSW",
            "cpt_code": "90834",
            "service_description": "Individual psychotherapy",
            "status": "ACTIVE",
        },
    )
    assert response.status_code in {201, 409}


def _patient(client: APIClient, headers: dict[str, str], member_id: str) -> int:
    response = client.post(
        "/api/patients",
        headers=headers,
        json={
            "first_name": "Report",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": member_id,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _claim(
    client: APIClient,
    headers: dict[str, str],
    provider_id: int,
    patient_id: int,
    claim_number: str,
    *,
    note: bytes = NOTE,
    signature_present: bool = True,
) -> int:
    response = client.post(
        "/api/claims",
        headers=headers,
        json={
            "provider_id": provider_id,
            "patient_id": patient_id,
            "claim_number": claim_number,
            "cpt_code": "90834",
            "diagnosis_code": "F41.1",
            "place_of_service": "11",
            "units": 1,
            "duration_minutes": 45,
            "signature_present": signature_present,
            "dla20_alignment_present": True,
        },
    )
    assert response.status_code == 201
    claim_id = response.json()["id"]
    uploaded = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=headers,
        data={"document_type": "progress_note"},
        files={"file": ("note.txt", note, "text/plain")},
    )
    assert uploaded.status_code == 201
    validated = client.post(f"/api/claims/{claim_id}/validate", headers=headers)
    assert validated.status_code == 200
    return claim_id


def _seed_report_claims(client: APIClient, headers: dict[str, str]) -> int:
    _ensure_cpt_mapping(client, headers)
    provider_id = _provider(client, headers, npi="5555555555")
    patient_id = _patient(client, headers, "RPT-001")
    _claim(client, headers, provider_id, patient_id, "RPT-PASS-001")
    patient_two = _patient(client, headers, "RPT-002")
    _claim(
        client,
        headers,
        provider_id,
        patient_two,
        "RPT-FAIL-001",
        note=NOTE.replace(b"Provider Signature: Clinician, LICSW", b"Unsigned draft"),
        signature_present=False,
    )
    return provider_id


def test_reports_endpoints(client: APIClient, auth_headers: dict[str, str]) -> None:
    _seed_report_claims(client, auth_headers)

    summary = client.get("/api/reports/organization-summary", headers=auth_headers)
    rules = client.get("/api/reports/rule-failure-analysis", headers=auth_headers)
    providers = client.get("/api/reports/provider-performance", headers=auth_headers)
    statuses = client.get("/api/reports/claim-status-summary", headers=auth_headers)
    trends = client.get("/api/reports/compliance-score-trends", headers=auth_headers)

    assert summary.status_code == 200
    assert summary.json()["total_claims"] == 2
    assert summary.json()["pass_rate"] == 50.0
    assert rules.status_code == 200
    assert any(row["rule_code"] == "SIGN-001" for row in rules.json())
    assert providers.status_code == 200
    assert providers.json()[0]["total_claims"] == 2
    assert statuses.json()["ai_validated"] == 2
    assert trends.status_code == 200
    assert trends.json()[0]["total_claims"] == 2


def test_report_csv_export_creates_notification(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    _seed_report_claims(client, auth_headers)

    response = client.get(
        "/api/reports/export/provider-performance.csv",
        headers=auth_headers,
    )
    notifications = client.get("/api/notifications", headers=auth_headers)

    assert response.status_code == 200
    assert "provider_name" in response.text
    assert any(item["type"] == "REPORT_GENERATED" for item in notifications.json())


def test_audit_log_filters_and_export(client: APIClient, auth_headers: dict[str, str]) -> None:
    provider_id = _provider(client, auth_headers, npi="6666666666")

    filtered = client.get(
        "/api/audit-logs",
        headers=auth_headers,
        params={"module": "PROVIDER", "search": str(provider_id)},
    )
    exported = client.get("/api/audit-logs/export.csv", headers=auth_headers)

    assert filtered.status_code == 200
    assert exported.status_code == 200
    assert "actor_email" in exported.text


def test_notification_mark_read_and_mark_all(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    _provider(client, auth_headers, npi="7777777777")
    notifications = client.get("/api/notifications", headers=auth_headers).json()
    notification_id = notifications[0]["id"]

    read = client.patch(f"/api/notifications/{notification_id}/read", headers=auth_headers)
    all_read = client.post("/api/notifications/mark-all-read", headers=auth_headers)

    assert read.status_code == 200
    assert read.json()["is_read"] is True
    assert all_read.status_code == 200
    assert "updated" in all_read.json()


def test_provider_license_type_used_in_credential_validation(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    _ensure_cpt_mapping(client, auth_headers)
    provider_id = _provider(client, auth_headers, npi="8888888888", license_type="LICSW")
    patient_id = _patient(client, auth_headers, "RPT-CRED")
    claim_id = _claim(client, auth_headers, provider_id, patient_id, "RPT-CRED-001")

    detail = client.get(f"/api/claims/{claim_id}", headers=auth_headers).json()
    credential = next(rule for rule in detail["rule_results"] if rule["rule_code"] == "CRED-001")

    assert credential["status"] == "PASS"
    assert "Master Data" in credential["evidence"]


def test_reports_are_organization_scoped(client: APIClient, auth_headers: dict[str, str]) -> None:
    _seed_report_claims(client, auth_headers)
    org = client.post(
        "/api/admin/organizations",
        headers=auth_headers,
        json={
            "name": "Scoped Reports",
            "email": "scoped-reports@example.com",
            "contact_person_first_name": "Scoped",
            "contact_person_last_name": "Admin",
        },
    ).json()
    with client.app.state.testing_session_local() as db:
        org_admin = db.query(User).filter(User.organization_id == org["id"]).one()
        token = create_access_token(org_admin.id)

    scoped = client.get(
        "/api/reports/organization-summary",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert scoped.status_code == 200
    assert scoped.json()["total_claims"] == 0


def test_rbac_denies_reports_and_audit_logs_without_permission(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    with client.app.state.testing_session_local() as db:
        admin = db.query(User).filter(User.email == "admin@example.com").one()
        permission = db.query(Permission).filter(Permission.code == "PROVIDERS.VIEW").one()
        role = Role(
            organization_id=admin.organization_id,
            name="NO_REPORTS",
            description="No report access",
            status="ACTIVE",
            is_system_role=False,
            permissions=[permission],
        )
        db.add(role)
        db.flush()
        password_hash = get_password_hash("Admin123!")
        user = User(
            organization_id=admin.organization_id,
            role_id=role.id,
            email="no-reports@example.com",
            first_name="No",
            last_name="Reports",
            full_name="No Reports",
            password_hash=password_hash,
            hashed_password=password_hash,
            role=role.name,
            status="ACTIVE",
            invitation_status="ACCEPTED",
            is_active=True,
        )
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/reports/organization-summary", headers=headers).status_code == 403
    assert client.get("/api/audit-logs", headers=headers).status_code == 403
