from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import (
    BhsMatrixRecord,
    Claim,
    ClaimAIStatus,
    ClaimReviewStatus,
    ClaimStatus,
    CptCredentialMapping,
    Rule,
    RuleResult,
)
from app.services.claim_extraction_service import ExtractedClaimFields

DEFAULT_RULES = [
    {
        "code": "DOC-001",
        "name": "Required documents uploaded",
        "description": "At least one required clinical document is uploaded.",
    },
    {
        "code": "CPT-001",
        "name": "CPT code present",
        "description": "A CPT or service code is present on the claim.",
    },
    {
        "code": "CRED-001",
        "name": "Provider license allowed",
        "description": "Provider license is allowed for the submitted CPT code.",
    },
    {
        "code": "POS-001",
        "name": "Place of service valid",
        "description": "The place of service code is present and valid for this POC.",
    },
    {
        "code": "DX-001",
        "name": "Diagnosis code present",
        "description": "A diagnosis code is present on the claim.",
    },
    {
        "code": "SIGN-001",
        "name": "Signature present",
        "description": "The claim documentation indicates a signature is present.",
    },
    {
        "code": "TIME-001",
        "name": "Duration/unit validation",
        "description": "Claim duration and units are internally consistent.",
    },
    {
        "code": "DLA-001",
        "name": "DLA-20 alignment present",
        "description": "Documentation includes DLA-20 alignment evidence.",
    },
]
ROADMAP_RULE_PLACEHOLDERS = [
    {
        "code": "TP-001",
        "name": "Treatment plan recency",
        "description": "Beta placeholder for treatment plan recency validation.",
        "is_active": False,
    },
    {
        "code": "TP-002",
        "name": "Treatment goals linked to service",
        "description": "Beta placeholder for treatment plan goal-to-service linkage validation.",
        "is_active": False,
    },
    {
        "code": "COD-001",
        "name": "Diagnosis-to-service coding alignment",
        "description": "Beta placeholder for ICD-10 to CPT coding alignment validation.",
        "is_active": False,
    },
    {
        "code": "BILL-001",
        "name": "Billing units and duration policy",
        "description": "Beta placeholder for payer-specific billing unit policy validation.",
        "is_active": False,
    },
    {
        "code": "BILL-002",
        "name": "Duplicate billing screen",
        "description": "Beta placeholder for duplicate billing detection.",
        "is_active": False,
    },
    {
        "code": "DOC-002",
        "name": "Progress note completeness",
        "description": "Beta placeholder for structured progress note completeness validation.",
        "is_active": False,
    },
    {
        "code": "DOC-003",
        "name": "Service date documented",
        "description": "Beta placeholder for service date documentation validation.",
        "is_active": False,
    },
    {
        "code": "CRED-002",
        "name": "Credential expiry and standing",
        "description": "Beta placeholder for credential expiration and standing validation.",
        "is_active": False,
    },
    {
        "code": "TRVL-001",
        "name": "Travel documentation justification",
        "description": "Beta placeholder for travel-time and mileage documentation validation.",
        "is_active": False,
    },
    {
        "code": "DLA-002",
        "name": "DLA-20 scoring recency",
        "description": "Beta placeholder for DLA-20 scoring recency validation.",
        "is_active": False,
    },
    {
        "code": "FRD-001",
        "name": "Fraud duplicate pattern screen",
        "description": "Beta placeholder for duplicate member/provider/date fraud detection.",
        "is_active": False,
    },
]
ROADMAP_RULES = [
    *[{**rule, "is_active": True} for rule in DEFAULT_RULES],
    *ROADMAP_RULE_PLACEHOLDERS,
]

VALID_PLACE_OF_SERVICE = {"02", "03", "10", "11", "12", "53", "57"}
REQUIRED_DOCUMENT_TYPES = {"clinical_note", "assessment", "treatment_plan", "progress_note"}
CPT_LICENSE_STATE_MAP = {
    "90832": {"CA", "CO", "FL", "GA", "IL", "NY", "TX", "WA"},
    "90834": {"CA", "CO", "FL", "GA", "IL", "NY", "TX", "WA"},
    "90837": {"CA", "CO", "FL", "GA", "IL", "NY", "TX", "WA"},
    "H0031": {"CA", "FL", "GA", "IL", "NY", "TX", "WA"},
    "H2019": {"CA", "CO", "FL", "GA", "IL", "NY", "TX", "WA"},
}
DEFAULT_ALLOWED_LICENSE_STATES = {"CA", "CO", "FL", "GA", "IL", "NY", "TX", "WA"}
PRIORITY_WEIGHTS = {"HIGH": 7.0, "MEDIUM": 4.0, "LOW": 2.5}


@dataclass(frozen=True)
class RuleEvaluation:
    rule_code: str
    rule_name: str
    status: str
    priority: str
    score_awarded: float
    failure_reason: str | None
    evidence: str | None
    recommendation: str | None

    @property
    def passed(self) -> bool:
        return self.status == "PASS"

    @property
    def message(self) -> str:
        return self.evidence if self.passed else self.failure_reason or "Rule failed"


def ensure_default_rules(db: Session) -> None:
    existing_by_code = {
        rule.code: rule for rule in db.scalars(select(Rule).where(Rule.code.is_not(None))).all()
    }
    for rule in ROADMAP_RULES:
        existing = existing_by_code.get(rule["code"])
        if existing is None:
            db.add(Rule(**rule))
            continue
        existing.name = rule["name"]
        existing.description = rule["description"]
        existing.is_active = bool(rule.get("is_active", True))
    db.commit()


def evaluate_claim(
    db: Session,
    claim: Claim,
    extracted_fields: ExtractedClaimFields,
) -> list[RuleEvaluation]:
    cpt_codes = _cpt_codes(claim, extracted_fields)
    diagnosis_codes = _diagnosis_codes(claim, extracted_fields)
    place_of_service = claim.place_of_service or extracted_fields.place_of_service
    duration_minutes = claim.duration_minutes or extracted_fields.duration_minutes
    has_signature = claim.signature_present or extracted_fields.has_signature
    has_dla20 = claim.dla20_alignment_present or extracted_fields.has_dla20
    document_types = {document.document_type for document in claim.documents}

    return [
        _rule(
            "DOC-001",
            "Required documents uploaded",
            "HIGH",
            bool(document_types & REQUIRED_DOCUMENT_TYPES)
            or extracted_fields.has_progress_note
            or extracted_fields.has_treatment_plan,
            "Required documentation found",
            "Required progress note, clinical note, assessment, or treatment plan is missing",
            "Upload a progress note, clinical note, assessment, or treatment plan.",
        ),
        _cpt_rule(db, cpt_codes),
        _credential_rule(db, claim, cpt_codes),
        _pos_rule(db, cpt_codes, place_of_service),
        _diagnosis_rule(db, cpt_codes, diagnosis_codes),
        _rule(
            "SIGN-001",
            "Signature present",
            "HIGH",
            has_signature,
            "Signature evidence found" if has_signature else None,
            "Signature is missing",
            "Add a provider signature or electronic signature attestation.",
        ),
        _rule(
            "TIME-001",
            "Duration/unit validation",
            "MEDIUM",
            _duration_valid(claim.units, duration_minutes),
            f"Duration {duration_minutes} minutes for {claim.units} unit(s)"
            if duration_minutes and claim.units
            else None,
            "Duration must be at least 15 minutes per unit",
            "Document service duration and verify units are consistent.",
        ),
        _rule(
            "DLA-001",
            "DLA-20 alignment present",
            "MEDIUM",
            has_dla20,
            "DLA-20 alignment evidence found" if has_dla20 else None,
            "DLA-20 alignment is missing",
            "Document DLA-20 alignment or clinical justification.",
        ),
    ]


def validate_claim(
    db: Session,
    claim: Claim,
    extracted_fields: ExtractedClaimFields,
) -> tuple[Claim, list[RuleResult]]:
    ensure_default_rules(db)
    rules = list(db.scalars(select(Rule).where(Rule.is_active.is_(True))).all())
    rule_by_code = {rule.code: rule for rule in rules}
    evaluations = evaluate_claim(db, claim, extracted_fields)

    db.execute(delete(RuleResult).where(RuleResult.claim_id == claim.id))
    results: list[RuleResult] = []
    for evaluation in evaluations:
        rule = rule_by_code[evaluation.rule_code]
        result = RuleResult(
            claim_id=claim.id,
            rule_id=rule.id,
            rule_code=rule.code,
            rule_name=evaluation.rule_name,
            status=evaluation.status,
            priority=evaluation.priority,
            score_awarded=evaluation.score_awarded,
            failure_reason=evaluation.failure_reason,
            evidence=evaluation.evidence,
            recommendation=evaluation.recommendation,
            passed=evaluation.passed,
            message=evaluation.message,
        )
        db.add(result)
        results.append(result)

    claim.compliance_score = calculate_compliance_score(evaluations)
    claim.status = (
        ClaimStatus.passed.value
        if all(evaluation.passed for evaluation in evaluations)
        else ClaimStatus.failed.value
    )
    claim.ai_status = ClaimAIStatus.validated.value
    claim.review_status = ClaimReviewStatus.pending.value
    db.commit()
    db.refresh(claim)
    for result in results:
        db.refresh(result)
    return claim, results


def calculate_compliance_score(evaluations: list[RuleEvaluation]) -> float:
    possible_score = sum(PRIORITY_WEIGHTS[evaluation.priority] for evaluation in evaluations)
    awarded_score = sum(evaluation.score_awarded for evaluation in evaluations)
    if possible_score == 0:
        return 0.0
    return round((awarded_score / possible_score) * 100, 2)


def validation_payload(
    claim: Claim,
    extracted_fields: ExtractedClaimFields,
    results: list[RuleResult],
) -> dict:
    return {
        "claim": claim,
        "claim_id": claim.id,
        "status": claim.status,
        "ai_status": claim.ai_status,
        "review_status": claim.review_status,
        "compliance_score": claim.compliance_score or 0.0,
        "validated_at": datetime.now(UTC),
        "extracted_fields": extracted_fields.to_dict(),
        "passed_rules": [result for result in results if result.passed],
        "failed_rules": [result for result in results if not result.passed],
        "results": results,
    }


def _rule(
    rule_code: str,
    rule_name: str,
    priority: str,
    passed: bool,
    evidence: str | None,
    failure_reason: str,
    recommendation: str,
) -> RuleEvaluation:
    return RuleEvaluation(
        rule_code=rule_code,
        rule_name=rule_name,
        status="PASS" if passed else "FAIL",
        priority=priority,
        score_awarded=PRIORITY_WEIGHTS[priority] if passed else 0.0,
        failure_reason=None if passed else failure_reason,
        evidence=evidence,
        recommendation=None if passed else recommendation,
    )


def _cpt_rule(db: Session, cpt_codes: list[str]) -> RuleEvaluation:
    if not cpt_codes:
        return _rule(
            "CPT-001",
            "CPT code present",
            "HIGH",
            False,
            None,
            "CPT code is missing",
            "Add the CPT or service code to the claim or supporting document.",
        )

    master_codes = set(
        db.scalars(
            select(BhsMatrixRecord.proc_code).where(BhsMatrixRecord.status == "ACTIVE")
        ).all()
    )
    master_codes.update(
        db.scalars(
            select(CptCredentialMapping.cpt_code).where(CptCredentialMapping.status == "ACTIVE")
        ).all()
    )
    if not master_codes:
        return _rule(
            "CPT-001",
            "CPT code present",
            "HIGH",
            True,
            "Fallback POC Logic: CPT code(s): "
            f"{', '.join(cpt_codes)}. No active CPT master data configured.",
            "CPT code is missing",
            "Add the CPT or service code to the claim or supporting document.",
        )

    matched = sorted(set(cpt_codes) & master_codes)
    fallback_known_codes = [code for code in cpt_codes if code in CPT_LICENSE_STATE_MAP]
    if not matched and fallback_known_codes:
        return _rule(
            "CPT-001",
            "CPT code present",
            "HIGH",
            True,
            "Fallback POC Logic: CPT code(s): "
            f"{', '.join(fallback_known_codes)} are known POC fallback codes.",
            "CPT code is missing",
            "Add the CPT or service code to the claim or supporting document.",
        )
    return _rule(
        "CPT-001",
        "CPT code present",
        "HIGH",
        bool(matched),
        f"Master Data: CPT code(s) {', '.join(matched)} found in active masters."
        if matched
        else None,
        f"CPT code(s) {', '.join(cpt_codes)} are not configured in active master data",
        "Add the CPT code to BHS Matrix or CPT Credential masters, or correct the claim code.",
    )


def _credential_rule(db: Session, claim: Claim, cpt_codes: list[str]) -> RuleEvaluation:
    if not cpt_codes:
        return _rule(
            "CRED-001",
            "Provider license allowed",
            "HIGH",
            False,
            None,
            "Provider credential cannot be validated without a CPT code",
            "Add the CPT code and verify provider credentialing.",
        )

    master_mappings = _active_cpt_mappings(db, cpt_codes)
    provider_credentials = _provider_credential_candidates(claim)
    if master_mappings:
        allowed_credentials = {mapping.license.upper() for mapping in master_mappings}
        matched = sorted(provider_credentials & allowed_credentials)
        if matched:
            return _rule(
                "CRED-001",
                "Provider license allowed",
                "HIGH",
                True,
                "Master Data: provider credential "
                f"{', '.join(matched)} allowed for CPT {', '.join(cpt_codes)}.",
                "Provider credential is not allowed for the CPT code",
                "Update provider credentialing or CPT Credential master data.",
            )

    fallback = _credential_fallback_rule(claim, cpt_codes)
    if master_mappings and fallback.passed:
        return _rule(
            "CRED-001",
            "Provider license allowed",
            "HIGH",
            True,
            "Fallback POC Logic: provider credential was not matched to CPT Credential master "
            f"data, so license state fallback accepted CPT {', '.join(cpt_codes)}.",
            "Provider license state or active status is not allowed for the CPT code",
            "Capture provider clinical credential or update CPT Credential master data.",
        )
    return fallback


def _credential_fallback_rule(claim: Claim, cpt_codes: list[str]) -> RuleEvaluation:
    provider_state = claim.provider.license_state.upper() if claim.provider else ""
    provider_active = bool(claim.provider and claim.provider.is_active)
    allowed_states = set().union(
        *(CPT_LICENSE_STATE_MAP.get(code, DEFAULT_ALLOWED_LICENSE_STATES) for code in cpt_codes)
    )
    passed = provider_active and bool(cpt_codes) and provider_state in allowed_states
    return _rule(
        "CRED-001",
        "Provider license allowed",
        "HIGH",
        passed,
        f"Provider license state {provider_state} allowed for CPT {', '.join(cpt_codes)}"
        if passed
        else None,
        "Provider license state or active status is not allowed for the CPT code",
        "Verify provider credentialing, license state, and CPT eligibility.",
    )


def _pos_rule(db: Session, cpt_codes: list[str], place_of_service: str | None) -> RuleEvaluation:
    bhs_records = _active_bhs_records(db, cpt_codes)
    if bhs_records:
        allowed_places = set().union(
            *(_places_of_service(record.allowed_places_of_service) for record in bhs_records)
        )
        passed = bool(place_of_service) and place_of_service in allowed_places
        return _rule(
            "POS-001",
            "Place of service valid",
            "MEDIUM",
            passed,
            "Master Data: place of service "
            f"{place_of_service} allowed by BHS Matrix for CPT {', '.join(cpt_codes)}."
            if passed
            else None,
            "Place of service is missing or not allowed by active BHS Matrix records",
            "Update the place of service or BHS Matrix allowed places for this CPT.",
        )

    passed = place_of_service in VALID_PLACE_OF_SERVICE
    return _rule(
        "POS-001",
        "Place of service valid",
        "MEDIUM",
        passed,
        f"Fallback POC Logic: place of service {place_of_service} is in the default allowed set."
        if passed
        else None,
        "Place of service is missing or invalid",
        "Add a valid place of service code.",
    )


def _diagnosis_rule(
    db: Session,
    cpt_codes: list[str],
    diagnosis_codes: list[str],
) -> RuleEvaluation:
    if not diagnosis_codes:
        return _rule(
            "DX-001",
            "Diagnosis code present",
            "HIGH",
            False,
            None,
            "Diagnosis code is missing",
            "Add at least one diagnosis code.",
        )
    bhs_records = _active_bhs_records(db, cpt_codes)
    allowed_codes = {record.icd10.upper() for record in bhs_records if record.icd10}
    if allowed_codes:
        matched = sorted(set(diagnosis_codes) & allowed_codes)
        return _rule(
            "DX-001",
            "Diagnosis code present",
            "HIGH",
            bool(matched),
            "Master Data: diagnosis code "
            f"{', '.join(matched)} matches BHS Matrix for CPT {', '.join(cpt_codes)}."
            if matched
            else None,
            "Diagnosis code is not mapped to this CPT in active BHS Matrix records",
            "Correct the diagnosis code or update BHS Matrix ICD-10 mapping.",
        )

    return _rule(
        "DX-001",
        "Diagnosis code present",
        "HIGH",
        True,
        f"Fallback POC Logic: diagnosis code(s): {', '.join(diagnosis_codes)}.",
        "Diagnosis code is missing",
        "Add at least one diagnosis code.",
    )


def _duration_valid(units: int | None, duration_minutes: int | None) -> bool:
    return (
        units is not None
        and duration_minutes is not None
        and units > 0
        and duration_minutes > 0
        and duration_minutes >= units * 15
    )


def _cpt_codes(claim: Claim, extracted_fields: ExtractedClaimFields) -> list[str]:
    if claim.cpt_code:
        return [claim.cpt_code.upper()]
    return extracted_fields.cpt_codes


def _diagnosis_codes(claim: Claim, extracted_fields: ExtractedClaimFields) -> list[str]:
    if claim.diagnosis_code:
        return [claim.diagnosis_code.upper()]
    return extracted_fields.diagnosis_codes


def _active_bhs_records(db: Session, cpt_codes: list[str]) -> list[BhsMatrixRecord]:
    if not cpt_codes:
        return []
    return list(
        db.scalars(
            select(BhsMatrixRecord).where(
                BhsMatrixRecord.status == "ACTIVE",
                BhsMatrixRecord.proc_code.in_(cpt_codes),
            )
        )
    )


def _active_cpt_mappings(db: Session, cpt_codes: list[str]) -> list[CptCredentialMapping]:
    if not cpt_codes:
        return []
    return list(
        db.scalars(
            select(CptCredentialMapping).where(
                CptCredentialMapping.status == "ACTIVE",
                CptCredentialMapping.cpt_code.in_(cpt_codes),
            )
        )
    )


def _provider_credential_candidates(claim: Claim) -> set[str]:
    if not claim.provider:
        return set()
    values = {
        claim.provider.license_type,
        claim.provider.license_number,
        claim.provider.license_state,
        claim.provider.specialty,
    }
    return {value.strip().upper() for value in values if value}


def _places_of_service(value: str) -> set[str]:
    return {part.strip() for part in value.split(",") if part.strip()}
