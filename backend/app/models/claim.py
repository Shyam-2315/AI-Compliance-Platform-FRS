from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.patient import Patient
    from app.models.provider import Provider
    from app.models.reviewer_decision import ReviewerDecision


class ClaimStatus(StrEnum):
    pending = "pending"
    passed = "passed"
    failed = "failed"


class ClaimAIStatus(StrEnum):
    pending = "PENDING"
    validated = "VALIDATED"


class ClaimReviewStatus(StrEnum):
    pending = "PENDING"
    approved = "APPROVED"
    failed = "FAILED"


class Claim(TimestampMixin, Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"), nullable=False)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)
    claim_number: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    cpt_code: Mapped[str | None] = mapped_column(String(16))
    diagnosis_code: Mapped[str | None] = mapped_column(String(16))
    place_of_service: Mapped[str | None] = mapped_column(String(4))
    units: Mapped[int | None] = mapped_column(Integer)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    signature_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dla20_alignment_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default=ClaimStatus.pending.value, nullable=False
    )
    ai_status: Mapped[str] = mapped_column(
        String(20), default=ClaimAIStatus.pending.value, nullable=False
    )
    review_status: Mapped[str] = mapped_column(
        String(20), default=ClaimReviewStatus.pending.value, nullable=False
    )
    compliance_score: Mapped[float | None] = mapped_column(Float)

    organization: Mapped[Organization] = relationship(back_populates="claims")
    provider: Mapped[Provider] = relationship(back_populates="claims")
    patient: Mapped[Patient] = relationship(back_populates="claims")
    documents: Mapped[list[ClaimDocument]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )
    ai_findings: Mapped[ClaimAIFinding | None] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )
    rule_results: Mapped[list[RuleResult]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )
    reviewer_decisions: Mapped[list[ReviewerDecision]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )


class ClaimDocument(TimestampMixin, Base):
    __tablename__ = "claim_documents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), nullable=False)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(128))
    path: Mapped[str] = mapped_column(String(512), nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    ocr_status: Mapped[str | None] = mapped_column(String(32))
    ocr_confidence: Mapped[float | None] = mapped_column(Float)
    extraction_source: Mapped[str | None] = mapped_column(String(40))
    ocr_error: Mapped[str | None] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    claim: Mapped[Claim] = relationship(back_populates="documents")


class ClaimAIFinding(TimestampMixin, Base):
    __tablename__ = "claim_ai_findings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), unique=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    red_flags: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    missing_documentation: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    compliance_risks: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    recommended_actions: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    claim: Mapped[Claim] = relationship(back_populates="ai_findings")


class Rule(TimestampMixin, Base):
    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    results: Mapped[list[RuleResult]] = relationship(back_populates="rule")


class RuleResult(TimestampMixin, Base):
    __tablename__ = "rule_results"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), nullable=False)
    rule_id: Mapped[int] = mapped_column(ForeignKey("rules.id"), nullable=False)
    rule_code: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    priority: Mapped[str] = mapped_column(String(10), nullable=False)
    score_awarded: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[str | None] = mapped_column(Text)
    recommendation: Mapped[str | None] = mapped_column(Text)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    claim: Mapped[Claim] = relationship(back_populates="rule_results")
    rule: Mapped[Rule] = relationship(back_populates="results")
