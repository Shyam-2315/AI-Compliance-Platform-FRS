from pathlib import Path
from shutil import copyfileobj
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession, require_permission
from app.core.config import settings
from app.models import (
    Claim,
    ClaimDocument,
    ClaimReviewStatus,
    ClaimStatus,
    Patient,
    Provider,
    ReviewerDecision,
)
from app.repositories.claims import ClaimRepository
from app.schemas.claim import (
    ClaimAIFindingRead,
    ClaimCreate,
    ClaimDetailRead,
    ClaimDocumentRead,
    ClaimRead,
    ClaimUpdate,
    ClaimValidationSummary,
    ReviewerDecisionCreate,
    ReviewerDecisionRead,
)
from app.services.ai_findings import generate_ai_findings
from app.services.audit import write_audit_log
from app.services.claim_extraction_service import extract_claim_fields_from_documents
from app.services.notifications import create_notification
from app.services.ocr_service import extract_text_from_file
from app.services.pdf import simple_pdf
from app.services.rule_engine import validate_claim, validation_payload

router = APIRouter()
ALLOWED_UPLOAD_SUFFIXES = {
    ".txt",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".docx",
}
ALLOWED_UPLOAD_CONTENT_TYPES = {
    "text/plain",
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "image/bmp",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _get_provider_or_404(db: DbSession, provider_id: int, organization_id: int) -> Provider:
    provider = db.scalar(
        select(Provider).where(
            Provider.id == provider_id,
            Provider.organization_id == organization_id,
        )
    )
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    return provider


def _get_patient_or_404(db: DbSession, patient_id: int, organization_id: int) -> Patient:
    patient = db.scalar(
        select(Patient).where(Patient.id == patient_id, Patient.organization_id == organization_id)
    )
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return patient


def _get_claim_or_404(db: DbSession, claim_id: int, organization_id: int) -> Claim:
    claim = db.scalar(
        select(Claim)
        .options(
            selectinload(Claim.provider),
            selectinload(Claim.patient),
            selectinload(Claim.documents),
            selectinload(Claim.rule_results),
            selectinload(Claim.reviewer_decisions),
            selectinload(Claim.ai_findings),
        )
        .where(Claim.id == claim_id, Claim.organization_id == organization_id)
    )
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


@router.get(
    "", response_model=list[ClaimRead], dependencies=[Depends(require_permission("CLAIMS", "VIEW"))]
)
async def list_claims(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> list:
    return ClaimRepository(db).list(current_user.organization_id, skip=skip, limit=limit)


@router.post(
    "",
    response_model=ClaimRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("CLAIMS", "ADD"))],
)
async def create_claim(payload: ClaimCreate, db: DbSession, current_user: CurrentUser):
    _get_provider_or_404(db, payload.provider_id, current_user.organization_id)
    _get_patient_or_404(db, payload.patient_id, current_user.organization_id)
    claim = ClaimRepository(db).create(
        {
            **payload.model_dump(),
            "organization_id": current_user.organization_id,
            "status": ClaimStatus.pending.value,
        }
    )
    write_audit_log(db, current_user, "claim.created", "claim", claim.id)
    db.commit()
    return claim


@router.get(
    "/{claim_id}",
    response_model=ClaimDetailRead,
    dependencies=[Depends(require_permission("CLAIMS", "VIEW"))],
)
async def get_claim(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = ClaimRepository(db).get_detail(claim_id, current_user.organization_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


@router.patch(
    "/{claim_id}",
    response_model=ClaimRead,
    dependencies=[Depends(require_permission("CLAIMS", "EDIT"))],
)
async def update_claim(
    claim_id: int,
    payload: ClaimUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    repository = ClaimRepository(db)
    claim = repository.get(claim_id, current_user.organization_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    update_data = payload.model_dump(exclude_unset=True)
    if "provider_id" in update_data:
        _get_provider_or_404(db, update_data["provider_id"], current_user.organization_id)
    if "patient_id" in update_data:
        _get_patient_or_404(db, update_data["patient_id"], current_user.organization_id)
    claim = repository.update(claim, update_data)
    write_audit_log(db, current_user, "claim.updated", "claim", claim.id)
    db.commit()
    return claim


@router.delete(
    "/{claim_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("CLAIMS", "DELETE"))],
)
async def delete_claim(claim_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    repository = ClaimRepository(db)
    claim = repository.get(claim_id, current_user.organization_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    repository.delete(claim)
    write_audit_log(db, current_user, "claim.deleted", "claim", claim_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{claim_id}/documents",
    response_model=ClaimDocumentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("CLAIMS", "EDIT"))],
)
async def upload_document(
    claim_id: int,
    db: DbSession,
    current_user: CurrentUser,
    document_type: Annotated[str, Form(...)],
    file: Annotated[UploadFile, File(...)],
):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    original_name = Path(file.filename or "document").name
    _validate_upload_file(original_name, file.content_type)
    stored_name = f"{claim.id}-{uuid4().hex}-{original_name}"
    destination = settings.upload_dir / stored_name
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as buffer:
        copyfileobj(file.file, buffer)

    ocr_result = extract_text_from_file(destination, file.content_type)
    document = ClaimDocument(
        organization_id=current_user.organization_id,
        claim_id=claim.id,
        uploaded_by_id=current_user.id,
        document_type=document_type,
        original_filename=original_name,
        stored_filename=stored_name,
        content_type=file.content_type,
        path=str(destination),
        extracted_text=ocr_result.extracted_text,
        ocr_status=ocr_result.ocr_status,
        ocr_confidence=ocr_result.ocr_confidence,
        extraction_source=ocr_result.extraction_source,
        ocr_error=ocr_result.ocr_error,
    )
    db.add(document)
    write_audit_log(db, current_user, "claim_document.uploaded", "claim", claim.id, original_name)
    db.commit()
    db.refresh(document)
    return document


def _validate_upload_file(filename: str, content_type: str | None) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix in ALLOWED_UPLOAD_SUFFIXES:
        return
    if content_type and content_type.lower() in ALLOWED_UPLOAD_CONTENT_TYPES:
        return
    allowed = ", ".join(sorted(ALLOWED_UPLOAD_SUFFIXES))
    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=f"Unsupported file type. Allowed file extensions: {allowed}",
    )


@router.post(
    "/{claim_id}/validate",
    response_model=ClaimValidationSummary,
    dependencies=[Depends(require_permission("CLAIMS", "EDIT"))],
)
async def validate_claim_endpoint(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    for document in claim.documents:
        if document.ocr_status:
            continue
        ocr_result = extract_text_from_file(document.path, document.content_type)
        document.extracted_text = ocr_result.extracted_text
        document.ocr_status = ocr_result.ocr_status
        document.ocr_confidence = ocr_result.ocr_confidence
        document.extraction_source = ocr_result.extraction_source
        document.ocr_error = ocr_result.ocr_error
    db.flush()

    extracted_fields = extract_claim_fields_from_documents(
        [document.extracted_text or "" for document in claim.documents]
    )
    claim, results = validate_claim(db, claim, extracted_fields)
    generate_ai_findings(db, claim)
    write_audit_log(db, current_user, "claim.validated", "claim", claim.id)
    create_notification(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        title="Claim validation completed",
        message=(
            f"Claim {claim.claim_number} validation completed "
            f"with score {claim.compliance_score}."
        ),
        type="CLAIM_VALIDATION_COMPLETED",
    )
    db.commit()
    return validation_payload(claim, extracted_fields, results)


@router.get(
    "/{claim_id}/ai-findings",
    response_model=ClaimAIFindingRead,
    dependencies=[Depends(require_permission("CLAIMS", "VIEW"))],
)
async def get_ai_findings(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    if claim.ai_findings is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI findings not found")
    return claim.ai_findings


@router.post(
    "/{claim_id}/ai-findings/generate",
    response_model=ClaimAIFindingRead,
    dependencies=[Depends(require_permission("CLAIMS", "EDIT"))],
)
async def generate_ai_findings_endpoint(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    finding = generate_ai_findings(db, claim)
    write_audit_log(db, current_user, "claim.ai_findings_generated", "claim", claim.id)
    db.commit()
    db.refresh(finding)
    return finding


@router.get(
    "/{claim_id}/report.pdf",
    dependencies=[Depends(require_permission("CLAIMS", "VIEW"))],
)
async def claim_report_pdf(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    lines = [
        f"Claim: {claim.claim_number}",
        f"Provider: {claim.provider.name if claim.provider else claim.provider_id}",
        f"Patient: {claim.patient.first_name if claim.patient else claim.patient_id}",
        f"Status: {claim.status}",
        f"AI Status: {claim.ai_status}",
        f"Review Status: {claim.review_status}",
        f"Compliance Score: {claim.compliance_score}",
        "",
        "Rule Results:",
        *[
            f"- {result.rule_code} {result.status}: {result.message}"
            for result in claim.rule_results
        ],
        "",
        "AI Findings:",
        claim.ai_findings.summary if claim.ai_findings else "No AI findings generated.",
        "",
        "Reviewer Decisions:",
        *[
            f"- {decision.decision}: {decision.notes or ''}"
            for decision in claim.reviewer_decisions
        ],
    ]
    return Response(
        content=simple_pdf("AI Compliance Platform - Claim Report", lines),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="claim_{claim.id}_report.pdf"'},
    )


@router.post(
    "/{claim_id}/review",
    response_model=ReviewerDecisionRead,
    dependencies=[Depends(require_permission("CLAIMS", "EDIT"))],
)
async def review_claim(
    claim_id: int,
    payload: ReviewerDecisionCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    claim.status = (
        ClaimStatus.passed.value if payload.decision == "approved" else ClaimStatus.failed.value
    )
    claim.review_status = (
        ClaimReviewStatus.approved.value
        if payload.decision == "approved"
        else ClaimReviewStatus.failed.value
    )
    decision = ReviewerDecision(
        organization_id=current_user.organization_id,
        claim_id=claim.id,
        reviewer_id=current_user.id,
        decision=payload.decision,
        notes=payload.notes,
    )
    db.add(decision)
    write_audit_log(db, current_user, "claim.reviewed", "claim", claim.id, payload.decision)
    db.commit()
    db.refresh(decision)
    return decision
