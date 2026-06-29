import importlib.util
from pathlib import Path

import pytest
from conftest import APIClient

from app.core.config import Settings
from app.models import Claim, Rule


def _provider(client: APIClient, headers: dict[str, str]) -> int:
    response = client.post(
        "/api/providers",
        headers=headers,
        json={
            "name": "Phase Six Provider",
            "npi": "6161616161",
            "license_number": "LIC-616",
            "license_type": "LICSW",
            "license_state": "TX",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _patient(client: APIClient, headers: dict[str, str]) -> int:
    response = client.post(
        "/api/patients",
        headers=headers,
        json={
            "first_name": "Phase",
            "last_name": "Six",
            "date_of_birth": "1990-01-01",
            "member_id": "PHASE6-001",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _claim(client: APIClient, headers: dict[str, str]) -> int:
    provider_id = _provider(client, headers)
    patient_id = _patient(client, headers)
    response = client.post(
        "/api/claims",
        headers=headers,
        json={
            "provider_id": provider_id,
            "patient_id": patient_id,
            "claim_number": "PHASE6-CLM-001",
            "units": 1,
            "duration_minutes": 45,
            "signature_present": True,
            "dla20_alignment_present": True,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_text(client: APIClient, headers: dict[str, str], claim_id: int) -> None:
    response = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=headers,
        data={"document_type": "progress_note"},
        files={
            "file": (
                "note.txt",
                b"Treatment Plan\nProgress Note\nDLA-20 Assessment\n"
                b"Diagnosis Code: F41.1\nCPT Code: 90834\nPlace of Service: 11\n"
                b"Duration: 45 minutes\nProvider Signature: Jane, LICSW",
                "text/plain",
            )
        },
    )
    assert response.status_code == 201
    assert response.json()["ocr_status"] == "PROCESSED"


def test_ocr_failure_does_not_crash_validation(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    claim_id = _claim(client, auth_headers)
    uploaded = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=auth_headers,
        data={"document_type": "progress_note"},
        files={"file": ("broken.pdf", b"%PDF-not-a-real-pdf", "application/pdf")},
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["ocr_status"] in {"FAILED", "SKIPPED"}

    validated = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)

    assert validated.status_code == 200
    assert validated.json()["status"] == "failed"


def test_upload_rejects_unsupported_file_type(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    claim_id = _claim(client, auth_headers)

    uploaded = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=auth_headers,
        data={"document_type": "progress_note"},
        files={"file": ("note.exe", b"opaque", "application/octet-stream")},
    )

    assert uploaded.status_code == 415
    assert "Unsupported file type" in uploaded.json()["detail"]


def test_ai_findings_generated_after_validation_and_endpoint(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    claim_id = _claim(client, auth_headers)
    _upload_text(client, auth_headers, claim_id)

    assert client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers).status_code == 200
    findings = client.get(f"/api/claims/{claim_id}/ai-findings", headers=auth_headers)

    assert findings.status_code == 200
    assert findings.json()["summary"]
    assert isinstance(findings.json()["recommended_actions"], list)


def test_claim_pdf_report_endpoint(client: APIClient, auth_headers: dict[str, str]) -> None:
    claim_id = _claim(client, auth_headers)
    _upload_text(client, auth_headers, claim_id)
    client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)

    response = client.get(f"/api/claims/{claim_id}/report.pdf", headers=auth_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_report_pdf_exports(client: APIClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/reports/export/organization-summary.pdf", headers=auth_headers)

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_production_config_rejects_unsafe_defaults() -> None:
    settings = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET_KEY="change-me-in-production",
        CORS_ALLOWED_ORIGINS="https://example.com",
    )

    try:
        settings.validate_production_configuration()
    except RuntimeError as exc:
        assert "JWT_SECRET_KEY" in str(exc)
    else:
        raise AssertionError("Production defaults should be rejected")


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        (
            {
                "ENVIRONMENT": "production",
                "DEBUG": False,
                "JWT_SECRET_KEY": "strong-secret-value",
                "CORS_ALLOWED_ORIGINS": "",
                "MFA_ENABLED": True,
                "AUTO_CREATE_TABLES": False,
            },
            "CORS_ALLOWED_ORIGINS",
        ),
        (
            {
                "ENVIRONMENT": "production",
                "DEBUG": False,
                "JWT_SECRET_KEY": "strong-secret-value",
                "CORS_ALLOWED_ORIGINS": "https://example.com",
                "MFA_ENABLED": False,
                "AUTO_CREATE_TABLES": False,
            },
            "MFA_ENABLED",
        ),
        (
            {
                "ENVIRONMENT": "production",
                "DEBUG": False,
                "JWT_SECRET_KEY": "strong-secret-value",
                "CORS_ALLOWED_ORIGINS": "https://example.com",
                "MFA_ENABLED": True,
                "AUTO_CREATE_TABLES": True,
            },
            "AUTO_CREATE_TABLES",
        ),
    ],
)
def test_production_config_rejects_unsafe_runtime_flags(
    overrides: dict[str, object],
    expected_message: str,
) -> None:
    settings = Settings(**overrides)

    with pytest.raises(RuntimeError, match=expected_message):
        settings.validate_production_configuration()


def test_demo_seed_script_is_idempotent(client: APIClient, monkeypatch) -> None:
    script_path = Path(__file__).resolve().parents[2] / "scripts" / "seed_demo_data.py"
    spec = importlib.util.spec_from_file_location("seed_demo_data", script_path)
    assert spec and spec.loader
    seed_demo_data = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed_demo_data)

    monkeypatch.setattr(seed_demo_data, "SessionLocal", client.app.state.testing_session_local)
    monkeypatch.setattr(seed_demo_data, "seed_database", lambda: None)

    seed_demo_data.main()
    seed_demo_data.main()

    with client.app.state.testing_session_local() as db:
        count = db.query(Claim).filter(Claim.claim_number == "DEMO-COMPLIANT-001").count()
        assert count == 1


def test_roadmap_rule_placeholders_seed_without_affecting_active_scoring(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    from test_claims import create_claim, create_patient, create_provider, upload_note

    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(
        client,
        auth_headers,
        provider_id,
        patient_id,
        claim_number="RULEMAP-001",
    )
    upload_note(client, auth_headers, claim_id)

    response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["passed_rules"]) == 8
    with client.app.state.testing_session_local() as db:
        rules = {rule.code: rule.is_active for rule in db.query(Rule).all()}
        assert len(rules) >= 19
        assert rules["TP-001"] is False
        assert rules["FRD-001"] is False
