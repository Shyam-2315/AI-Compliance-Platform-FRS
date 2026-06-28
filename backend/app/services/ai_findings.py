import json
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Claim, ClaimAIFinding


@dataclass(frozen=True)
class AIFindingsPayload:
    summary: str
    red_flags: list[str]
    missing_documentation: list[str]
    compliance_risks: list[str]
    recommended_actions: list[str]
    confidence_score: float


class LocalAIFindingsProvider:
    def generate(self, claim: Claim) -> AIFindingsPayload:
        failed_rules = [result for result in claim.rule_results if not result.passed]
        red_flags = [
            result.failure_reason or result.message
            for result in failed_rules
            if result.priority == "HIGH"
        ]
        missing_documentation = [
            result.rule_name
            for result in failed_rules
            if "missing" in (result.failure_reason or "").lower()
        ]
        compliance_risks = [
            f"{result.rule_code}: {result.failure_reason or result.message}"
            for result in failed_rules
        ]
        recommended_actions = [
            result.recommendation
            for result in failed_rules
            if result.recommendation
        ]
        score = float(claim.compliance_score or 0.0)
        if failed_rules:
            summary = (
                f"Claim {claim.claim_number} has {len(failed_rules)} compliance finding(s) "
                f"and a compliance score of {score}."
            )
        else:
            summary = (
                f"Claim {claim.claim_number} passed automated compliance validation "
                f"with a score of {score}."
            )
        confidence = 0.95 if claim.rule_results else 0.65
        return AIFindingsPayload(
            summary=summary,
            red_flags=red_flags,
            missing_documentation=missing_documentation,
            compliance_risks=compliance_risks,
            recommended_actions=recommended_actions
            or ["Continue reviewer verification and retain supporting documentation."],
            confidence_score=confidence,
        )


class ExternalAIFindingsProvider:
    def generate(self, claim: Claim) -> AIFindingsPayload:
        return LocalAIFindingsProvider().generate(claim)


def generate_ai_findings(db: Session, claim: Claim) -> ClaimAIFinding:
    payload = LocalAIFindingsProvider().generate(claim)
    finding = db.scalar(select(ClaimAIFinding).where(ClaimAIFinding.claim_id == claim.id))
    if finding is None:
        finding = ClaimAIFinding(organization_id=claim.organization_id, claim_id=claim.id)
        db.add(finding)
    finding.summary = payload.summary
    finding.red_flags = json.dumps(payload.red_flags)
    finding.missing_documentation = json.dumps(payload.missing_documentation)
    finding.compliance_risks = json.dumps(payload.compliance_risks)
    finding.recommended_actions = json.dumps(payload.recommended_actions)
    finding.confidence_score = payload.confidence_score
    finding.generated_at = datetime.now(UTC)
    db.flush()
    return finding
