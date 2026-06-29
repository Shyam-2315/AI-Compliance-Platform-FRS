from io import BytesIO
from zipfile import ZipFile

from conftest import APIClient

COMPLIANT_NOTE = b"""
Clinical progress note
Service Date: 2026-06-01
CPT: 90837
Diagnosis Code: F41.1
Place of Service: 11
Duration: 60 minutes
DLA-20 alignment reviewed.
Treatment plan goals addressed.
Electronically signed by Jane Clinician
"""


def create_provider(client: APIClient, headers: dict[str, str]) -> int:
    response = client.post(
        "/api/providers",
        headers=headers,
        json={
            "name": "Jane Clinician",
            "npi": "1234567890",
            "license_number": "TX-123",
            "license_state": "TX",
            "specialty": "Behavioral Health",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_patient(client: APIClient, headers: dict[str, str]) -> int:
    response = client.post(
        "/api/patients",
        headers=headers,
        json={
            "first_name": "Alex",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": "M-001",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_claim(
    client: APIClient,
    headers: dict[str, str],
    provider_id: int,
    patient_id: int,
    claim_number: str = "CLM-001",
    **overrides,
) -> int:
    payload = {
        "provider_id": provider_id,
        "patient_id": patient_id,
        "claim_number": claim_number,
        "units": 4,
    }
    payload.update(overrides)
    response = client.post("/api/claims", headers=headers, json=payload)
    assert response.status_code == 201
    return response.json()["id"]


def upload_note(
    client: APIClient,
    headers: dict[str, str],
    claim_id: int,
    text: bytes = COMPLIANT_NOTE,
):
    response = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=headers,
        data={"document_type": "clinical_note"},
        files={"file": ("note.txt", text, "text/plain")},
    )
    assert response.status_code == 201
    return response


def docx_bytes(text: str) -> bytes:
    relationship_type = (
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
        "officeDocument"
    )
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            (
                "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
                "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
                "<Default Extension=\"rels\" "
                "ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
                "<Default Extension=\"xml\" ContentType=\"application/xml\"/>"
                "<Override PartName=\"/word/document.xml\" "
                "ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml\"/>"
                "</Types>"
            ),
        )
        archive.writestr(
            "_rels/.rels",
            (
                "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
                "<Relationships "
                "xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
                f"<Relationship Id=\"rId1\" Type=\"{relationship_type}\" "
                "Target=\"word/document.xml\"/>"
                "</Relationships>"
            ),
        )
        paragraphs = "".join(
            f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>"
            for line in text.splitlines()
            if line.strip()
        )
        archive.writestr(
            "word/document.xml",
            f"""<?xml version="1.0" encoding="UTF-8"?>
            <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
              <w:body>{paragraphs}</w:body>
            </w:document>""",
        )
    return buffer.getvalue()


def test_upload_txt_document_extracts_text(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)

    upload_response = upload_note(client, auth_headers, claim_id)
    document = upload_response.json()

    assert document["ocr_status"] == "PROCESSED"
    assert document["extraction_source"] == "TEXT_FILE"
    assert document["ocr_confidence"] == 1.0
    assert "CPT: 90837" in document["extracted_text"]
    assert document["ocr_error"] is None
    assert document["uploaded_at"] is not None


def test_upload_docx_document_extracts_text(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)

    response = client.post(
        f"/api/claims/{claim_id}/documents",
        headers=auth_headers,
        data={"document_type": "progress_note"},
        files={
            "file": (
                "note.docx",
                docx_bytes(
                    "Treatment Plan\nProgress Note\nDiagnosis Code: F41.1\nCPT Code: 90837"
                ),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 201
    document = response.json()
    assert document["ocr_status"] == "PROCESSED"
    assert document["extraction_source"] == "DOCX_TEXT"
    assert "CPT Code: 90837" in document["extracted_text"]


def test_validate_claim_with_complete_compliant_text(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)
    upload_note(client, auth_headers, claim_id)

    validation_response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)
    assert validation_response.status_code == 200
    validation = validation_response.json()

    assert validation["status"] == "passed"
    assert validation["ai_status"] == "VALIDATED"
    assert validation["review_status"] == "PENDING"
    assert validation["compliance_score"] == 100.0
    assert validation["extracted_fields"]["cpt_codes"] == ["90837"]
    assert validation["extracted_fields"]["diagnosis_codes"] == ["F41.1"]
    assert validation["extracted_fields"]["place_of_service"] == "11"
    assert validation["extracted_fields"]["duration_minutes"] == 60
    assert len(validation["passed_rules"]) == 8
    assert validation["failed_rules"] == []


def test_validate_claim_with_missing_signature(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)
    upload_note(
        client,
        auth_headers,
        claim_id,
        COMPLIANT_NOTE.replace(b"Electronically signed by Jane Clinician", b"Unsigned draft"),
    )

    validation_response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)
    assert validation_response.status_code == 200
    validation = validation_response.json()

    assert validation["status"] == "failed"
    failed_codes = {rule["rule_code"] for rule in validation["failed_rules"]}
    assert "SIGN-001" in failed_codes
    assert validation["compliance_score"] < 100


def test_validate_claim_with_missing_diagnosis_code(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)
    upload_note(
        client,
        auth_headers,
        claim_id,
        COMPLIANT_NOTE.replace(b"Diagnosis Code: F41.1", b"Diagnosis Code:"),
    )

    validation_response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)
    assert validation_response.status_code == 200
    validation = validation_response.json()

    assert validation["status"] == "failed"
    failed_codes = {rule["rule_code"] for rule in validation["failed_rules"]}
    assert "DX-001" in failed_codes
    assert validation["extracted_fields"]["diagnosis_codes"] == []


def test_rule_results_are_stored_after_validation(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)
    upload_note(client, auth_headers, claim_id)

    validation_response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)
    assert validation_response.status_code == 200

    detail_response = client.get(f"/api/claims/{claim_id}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert len(detail["rule_results"]) == 8
    assert {result["status"] for result in detail["rule_results"]} == {"PASS"}
    assert all("priority" in result for result in detail["rule_results"])
    assert all("score_awarded" in result for result in detail["rule_results"])


def test_dashboard_summary_updates_after_validation_and_review(
    client: APIClient,
    auth_headers: dict[str, str],
) -> None:
    provider_id = create_provider(client, auth_headers)
    patient_id = create_patient(client, auth_headers)
    claim_id = create_claim(client, auth_headers, provider_id, patient_id)
    upload_note(client, auth_headers, claim_id)

    validation_response = client.post(f"/api/claims/{claim_id}/validate", headers=auth_headers)
    assert validation_response.status_code == 200
    assert validation_response.json()["claim"]["review_status"] == "PENDING"

    review_response = client.post(
        f"/api/claims/{claim_id}/review",
        headers=auth_headers,
        json={"decision": "approved", "notes": "Documentation supports the claim."},
    )
    assert review_response.status_code == 200
    assert review_response.json()["decision"] == "approved"

    detail_response = client.get(f"/api/claims/{claim_id}", headers=auth_headers)
    assert detail_response.status_code == 200
    assert detail_response.json()["review_status"] == "APPROVED"

    summary_response = client.get("/api/dashboard/summary", headers=auth_headers)
    assert summary_response.status_code == 200
    summary = summary_response.json()
    assert summary["total_claims"] == 1
    assert summary["passed_claims"] == 1
    assert summary["failed_claims"] == 0
    assert summary["pending_claims"] == 0
    assert summary["average_compliance_score"] == 100.0
    assert summary["total_providers"] == 1
    assert summary["total_patients"] == 1
