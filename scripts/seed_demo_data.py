#!/usr/bin/env python
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal, seed_database  # noqa: E402
from app.models import (  # noqa: E402
    BhsMatrixRecord,
    Claim,
    ClaimDocument,
    CptCredentialMapping,
    Patient,
    Provider,
    User,
)
from app.services.ai_findings import generate_ai_findings  # noqa: E402
from app.services.claim_extraction_service import extract_claim_fields_from_documents  # noqa: E402
from app.services.rule_engine import validate_claim  # noqa: E402


COMPLIANT_TEXT = """Treatment Plan
Progress Note
DLA-20 Assessment
Patient diagnosis: F41.1
CPT Code: 90834
Place of Service: 11
Duration: 45 minutes
Units: 1
Provider Signature: John Smith, LICSW
Service Date: 2026-06-26
"""

FAILING_TEXT = """Progress Note
CPT Code: 90834
Place of Service: 99
Duration: 10 minutes
Unsigned draft
"""


def main() -> None:
    seed_database()
    upload_dir = BACKEND / "uploads" / "demo"
    upload_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.email == "admin@example.com"))
        if admin is None:
            raise RuntimeError("Seed admin is missing")
        _masters(db)
        provider = _provider(db, admin.organization_id)
        patient = _patient(db, admin.organization_id)
        _claim(db, admin, provider, patient, "DEMO-COMPLIANT-001", COMPLIANT_TEXT, upload_dir)
        _claim(db, admin, provider, patient, "DEMO-FAILING-001", FAILING_TEXT, upload_dir)
        db.commit()
    print("Demo data seeded.")


def _masters(db):
    if not db.scalar(select(BhsMatrixRecord).where(BhsMatrixRecord.bhs_id == "DEMO-BHS-90834")):
        db.add(
            BhsMatrixRecord(
                bhs_id="DEMO-BHS-90834",
                service_category="Behavioral Health",
                service="Individual psychotherapy",
                proc_code="90834",
                allowed_places_of_service="11",
                icd10="F41.1",
                status="ACTIVE",
            )
        )
    if not db.scalar(
        select(CptCredentialMapping).where(
            CptCredentialMapping.license == "LICSW",
            CptCredentialMapping.cpt_code == "90834",
        )
    ):
        db.add(
            CptCredentialMapping(
                license="LICSW",
                cpt_code="90834",
                service_description="Individual psychotherapy",
                status="ACTIVE",
            )
        )


def _provider(db, organization_id: int) -> Provider:
    provider = db.scalar(select(Provider).where(Provider.npi == "1999999999"))
    if provider:
        return provider
    provider = Provider(
        organization_id=organization_id,
        name="Demo LICSW Provider",
        npi="1999999999",
        license_number="LIC-DEMO",
        license_type="LICSW",
        license_state="TX",
        specialty="Behavioral Health",
        is_active=True,
    )
    db.add(provider)
    db.flush()
    return provider


def _patient(db, organization_id: int) -> Patient:
    patient = db.scalar(select(Patient).where(Patient.member_id == "DEMO-MEMBER-001"))
    if patient:
        return patient
    patient = Patient(
        organization_id=organization_id,
        first_name="Demo",
        last_name="Patient",
        date_of_birth=date(1990, 1, 1),
        member_id="DEMO-MEMBER-001",
    )
    db.add(patient)
    db.flush()
    return patient


def _claim(db, admin: User, provider: Provider, patient: Patient, number: str, text: str, upload_dir: Path):
    claim = db.scalar(select(Claim).where(Claim.claim_number == number))
    if claim is None:
        claim = Claim(
            organization_id=admin.organization_id,
            provider_id=provider.id,
            patient_id=patient.id,
            claim_number=number,
            cpt_code="90834",
            diagnosis_code="F41.1" if "F41.1" in text else None,
            place_of_service="11" if "Place of Service: 11" in text else "99",
            units=1,
            duration_minutes=45 if "45 minutes" in text else 10,
            signature_present="Signature" in text,
            dla20_alignment_present="DLA-20" in text,
            status="pending",
        )
        db.add(claim)
        db.flush()
    if not claim.documents:
        path = upload_dir / f"{number}.txt"
        path.write_text(text)
        db.add(
            ClaimDocument(
                organization_id=admin.organization_id,
                claim_id=claim.id,
                uploaded_by_id=admin.id,
                document_type="progress_note",
                original_filename=path.name,
                stored_filename=path.name,
                content_type="text/plain",
                path=str(path),
                extracted_text=text,
                ocr_status="PROCESSED",
                ocr_confidence=1.0,
                extraction_source="TEXT_FILE",
            )
        )
        db.flush()
    extracted = extract_claim_fields_from_documents([doc.extracted_text or "" for doc in claim.documents])
    validate_claim(db, claim, extracted)
    generate_ai_findings(db, claim)


if __name__ == "__main__":
    main()
