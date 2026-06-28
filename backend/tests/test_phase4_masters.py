from conftest import APIClient

from app.core.security import create_access_token
from app.models import AuditLog, Role, User


def _bhs_payload(**overrides):
    payload = {
        "bhs_id": "BHS-001",
        "service_category": "Behavioral Health",
        "service": "Individual psychotherapy",
        "proc_code": "90834",
        "allowed_places_of_service": "11",
        "icd10": "F41.1",
        "status": "ACTIVE",
    }
    payload.update(overrides)
    return payload


def _cpt_payload(**overrides):
    payload = {
        "license": "LICSW",
        "cpt_code": "90834",
        "service_description": "Individual psychotherapy",
        "status": "ACTIVE",
    }
    payload.update(overrides)
    return payload


def _create_provider(
    client: APIClient,
    headers: dict[str, str],
    *,
    license_number: str = "LICSW",
    license_state: str = "ZZ",
    npi: str = "2222222222",
) -> int:
    response = client.post(
        "/api/providers",
        headers=headers,
        json={
            "name": "Master Data Clinician",
            "npi": npi,
            "license_number": license_number,
            "license_state": license_state,
            "specialty": "Behavioral Health",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_patient(client: APIClient, headers: dict[str, str], member_id: str = "MD-001") -> int:
    response = client.post(
        "/api/patients",
        headers=headers,
        json={
            "first_name": "Master",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": member_id,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_claim(
    client: APIClient,
    headers: dict[str, str],
    provider_id: int,
    patient_id: int,
    *,
    claim_number: str = "MD-CLM-001",
    cpt_code: str = "90834",
    place_of_service: str = "11",
) -> int:
    response = client.post(
        "/api/claims",
        headers=headers,
        json={
            "provider_id": provider_id,
            "patient_id": patient_id,
            "claim_number": claim_number,
            "cpt_code": cpt_code,
            "diagnosis_code": "F41.1",
            "place_of_service": place_of_service,
            "units": 1,
            "duration_minutes": 45,
            "signature_present": True,
            "dla20_alignment_present": True,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_note(client: APIClient, headers: dict[str, str], claim_id: int) -> None:
    response = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=headers,
        data={"document_type": "progress_note"},
        files={
            "file": (
                "note.txt",
                b"Treatment Plan\nProgress Note\nDLA-20 Assessment\n"
                b"Provider Signature: Jane, LICSW",
                "text/plain",
            )
        },
    )
    assert response.status_code == 201


def test_create_bhs_matrix_record_and_duplicate_rejection(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    response = client.post("/api/masters/bhs-matrix", headers=auth_headers, json=_bhs_payload())
    assert response.status_code == 201
    assert response.json()["bhs_id"] == "BHS-001"

    duplicate = client.post("/api/masters/bhs-matrix", headers=auth_headers, json=_bhs_payload())
    assert duplicate.status_code == 409


def test_import_and_export_bhs_csv(client: APIClient, auth_headers: dict[str, str]) -> None:
    csv_body = (
        "bhs_id,service_category,service,proc_code,mod1,mod2,mod3,mod4,"
        "allowed_places_of_service,icd10,status\n"
        "BHS-IMPORT-1,Behavioral Health,Therapy,90834,,,,,11,F41.1,ACTIVE\n"
    )
    imported = client.post(
        "/api/masters/bhs-matrix/import",
        headers=auth_headers,
        files={"file": ("bhs.csv", csv_body.encode(), "text/csv")},
    )
    assert imported.status_code == 200
    assert imported.json()["imported_rows"] == 1
    assert imported.json()["failed_rows"] == 0

    exported = client.get(
        "/api/masters/bhs-matrix/export?keyword=BHS-IMPORT-1",
        headers=auth_headers,
    )
    assert exported.status_code == 200
    assert "BHS-IMPORT-1" in exported.text


def test_create_cpt_credential_constraints(client: APIClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/masters/cpt-credentials",
        headers=auth_headers,
        json=_cpt_payload(),
    )
    assert response.status_code == 201

    duplicate = client.post(
        "/api/masters/cpt-credentials",
        headers=auth_headers,
        json=_cpt_payload(),
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/api/masters/cpt-credentials",
        headers=auth_headers,
        json=_cpt_payload(cpt_code="9083"),
    )
    assert invalid.status_code == 422


def test_import_cpt_credential_csv(client: APIClient, auth_headers: dict[str, str]) -> None:
    csv_body = "license,cpt_code,service_description,status\nLICSW,90837,Extended therapy,ACTIVE\n"
    imported = client.post(
        "/api/masters/cpt-credentials/import",
        headers=auth_headers,
        files={"file": ("cpt.csv", csv_body.encode(), "text/csv")},
    )
    assert imported.status_code == 200
    assert imported.json()["imported_rows"] == 1


def test_rule_engine_uses_cpt_credential_master_data(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    assert client.post(
        "/api/masters/cpt-credentials",
        headers=auth_headers,
        json=_cpt_payload(cpt_code="90834"),
    ).status_code == 201
    provider_id = _create_provider(client, auth_headers, license_number="LICSW")
    patient_id = _create_patient(client, auth_headers, "MD-CRED")
    claim_id = _create_claim(client, auth_headers, provider_id, patient_id)
    _upload_note(client, auth_headers, claim_id)

    validation = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers).json()
    credential_rule = next(
        rule for rule in validation["results"] if rule["rule_code"] == "CRED-001"
    )

    assert credential_rule["status"] == "PASS"
    assert "Master Data" in credential_rule["evidence"]


def test_rule_engine_uses_bhs_matrix_pos_data(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    assert client.post(
        "/api/masters/bhs-matrix",
        headers=auth_headers,
        json=_bhs_payload(bhs_id="BHS-POS", allowed_places_of_service="99"),
    ).status_code == 201
    provider_id = _create_provider(client, auth_headers, license_state="TX", npi="3333333333")
    patient_id = _create_patient(client, auth_headers, "MD-POS")
    claim_id = _create_claim(
        client,
        auth_headers,
        provider_id,
        patient_id,
        claim_number="MD-POS-CLM",
        place_of_service="99",
    )
    _upload_note(client, auth_headers, claim_id)

    validation = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers).json()
    pos_rule = next(rule for rule in validation["results"] if rule["rule_code"] == "POS-001")

    assert pos_rule["status"] == "PASS"
    assert "Master Data" in pos_rule["evidence"]


def test_fallback_rule_behavior_still_works_when_master_data_missing(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = _create_provider(
        client,
        auth_headers,
        license_number="TX-123",
        license_state="TX",
        npi="4444444444",
    )
    patient_id = _create_patient(client, auth_headers, "MD-FALLBACK")
    claim_id = _create_claim(
        client,
        auth_headers,
        provider_id,
        patient_id,
        claim_number="MD-FALLBACK-CLM",
        cpt_code="H2019",
    )
    _upload_note(client, auth_headers, claim_id)

    validation = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers).json()
    cpt_rule = next(rule for rule in validation["results"] if rule["rule_code"] == "CPT-001")

    assert validation["status"] == "passed"
    assert "Fallback POC Logic" in cpt_rule["evidence"]


def test_rbac_denies_non_permitted_user_from_modifying_masters(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    with client.app.state.testing_session_local() as db:
        viewer_role = db.query(Role).filter(Role.name == "VIEWER").one()
        admin = db.query(User).filter(User.email == "admin@example.com").one()
        viewer = User(
            organization_id=admin.organization_id,
            role_id=viewer_role.id,
            email="viewer@example.com",
            first_name="View",
            last_name="Only",
            full_name="View Only",
            password_hash="unused",
            hashed_password="unused",
            role="VIEWER",
            status="ACTIVE",
            invitation_status="ACCEPTED",
            is_active=True,
        )
        db.add(viewer)
        db.commit()
        token = create_access_token(viewer.id)
    response = client.post(
        "/api/masters/bhs-matrix",
        headers={"Authorization": f"Bearer {token}"},
        json=_bhs_payload(bhs_id="BHS-DENIED"),
    )

    assert response.status_code == 403


def test_audit_logs_created_for_master_actions(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    created = client.post(
        "/api/masters/cpt-credentials",
        headers=auth_headers,
        json=_cpt_payload(cpt_code="90839"),
    )
    assert created.status_code == 201

    with client.app.state.testing_session_local() as db:
        actions = {log.action for log in db.query(AuditLog).all()}
        assert "cpt_credential.created" in actions
