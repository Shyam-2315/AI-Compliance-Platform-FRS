import json
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.base import TimestampedSchema


class ClaimBase(BaseModel):
    provider_id: int
    patient_id: int
    claim_number: str = Field(min_length=1, max_length=64)
    cpt_code: str | None = Field(default=None, max_length=16)
    diagnosis_code: str | None = Field(default=None, max_length=16)
    place_of_service: str | None = Field(default=None, max_length=4)
    units: int | None = Field(default=None, ge=0)
    duration_minutes: int | None = Field(default=None, ge=0)
    signature_present: bool = False
    dla20_alignment_present: bool = False


class ClaimCreate(ClaimBase):
    pass


class ClaimUpdate(BaseModel):
    provider_id: int | None = None
    patient_id: int | None = None
    claim_number: str | None = Field(default=None, min_length=1, max_length=64)
    cpt_code: str | None = Field(default=None, max_length=16)
    diagnosis_code: str | None = Field(default=None, max_length=16)
    place_of_service: str | None = Field(default=None, max_length=4)
    units: int | None = Field(default=None, ge=0)
    duration_minutes: int | None = Field(default=None, ge=0)
    signature_present: bool | None = None
    dla20_alignment_present: bool | None = None


class ClaimDocumentRead(TimestampedSchema):
    id: int
    claim_id: int
    document_type: str
    original_filename: str
    stored_filename: str
    content_type: str | None
    path: str
    extracted_text: str | None
    ocr_status: str | None
    ocr_confidence: float | None = None
    extraction_source: str | None = None
    ocr_error: str | None
    uploaded_at: datetime


class RuleResultRead(TimestampedSchema):
    id: int
    rule_id: int
    rule_code: str
    rule_name: str
    status: str
    priority: str
    score_awarded: float
    failure_reason: str | None
    evidence: str | None
    recommendation: str | None
    passed: bool
    message: str


class ReviewerDecisionCreate(BaseModel):
    decision: str = Field(pattern="^(approved|failed)$")
    notes: str | None = None


class ReviewerDecisionRead(TimestampedSchema):
    id: int
    claim_id: int
    reviewer_id: int
    decision: str
    notes: str | None


class ClaimAIFindingRead(TimestampedSchema):
    id: int
    claim_id: int
    summary: str
    red_flags: list[str]
    missing_documentation: list[str]
    compliance_risks: list[str]
    recommended_actions: list[str]
    confidence_score: float
    generated_at: datetime

    @field_validator(
        "red_flags",
        "missing_documentation",
        "compliance_risks",
        "recommended_actions",
        mode="before",
    )
    @classmethod
    def parse_json_list(cls, value):
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else []
            except json.JSONDecodeError:
                return []
        return value


class ClaimRead(ClaimBase, TimestampedSchema):
    id: int
    organization_id: int
    status: str
    ai_status: str
    review_status: str
    compliance_score: float | None


class ClaimDetailRead(ClaimRead):
    documents: list[ClaimDocumentRead] = Field(default_factory=list)
    rule_results: list[RuleResultRead] = Field(default_factory=list)
    reviewer_decisions: list[ReviewerDecisionRead] = Field(default_factory=list)
    ai_findings: ClaimAIFindingRead | None = None


class ExtractedClaimFields(BaseModel):
    cpt_codes: list[str] = Field(default_factory=list)
    diagnosis_codes: list[str] = Field(default_factory=list)
    place_of_service: str | None = None
    duration_minutes: int | None = None
    has_signature: bool = False
    has_dla20: bool = False
    has_treatment_plan: bool = False
    has_progress_note: bool = False
    service_date: date | None = None


class ClaimValidationSummary(BaseModel):
    claim: ClaimRead
    claim_id: int
    status: str
    ai_status: str
    review_status: str
    compliance_score: float
    validated_at: datetime
    extracted_fields: ExtractedClaimFields
    passed_rules: list[RuleResultRead]
    failed_rules: list[RuleResultRead]
    results: list[RuleResultRead]
