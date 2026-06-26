from pathlib import Path
from shutil import copyfileobj
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession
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
    ClaimCreate,
    ClaimDetailRead,
    ClaimDocumentRead,
    ClaimRead,
    ClaimUpdate,
    ClaimValidationSummary,
    ReviewerDecisionCreate,
    ReviewerDecisionRead,
)
from app.services.audit import write_audit_log
from app.services.claim_extraction_service import extract_claim_fields_from_documents
from app.services.ocr_service import extract_text_from_file
from app.services.rule_engine import validate_claim, validation_payload

router = APIRouter()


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
        )
        .where(Claim.id == claim_id, Claim.organization_id == organization_id)
    )
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


@router.get("", response_model=list[ClaimRead])
async def list_claims(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> list:
    return ClaimRepository(db).list(current_user.organization_id, skip=skip, limit=limit)


@router.post("", response_model=ClaimRead, status_code=status.HTTP_201_CREATED)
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


@router.get("/{claim_id}", response_model=ClaimDetailRead)
async def get_claim(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = ClaimRepository(db).get_detail(claim_id, current_user.organization_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


@router.patch("/{claim_id}", response_model=ClaimRead)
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


@router.delete("/{claim_id}", status_code=status.HTTP_204_NO_CONTENT)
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
        ocr_error=ocr_result.ocr_error,
    )
    db.add(document)
    write_audit_log(db, current_user, "claim_document.uploaded", "claim", claim.id, original_name)
    db.commit()
    db.refresh(document)
    return document


@router.post("/{claim_id}/validate", response_model=ClaimValidationSummary)
async def validate_claim_endpoint(claim_id: int, db: DbSession, current_user: CurrentUser):
    claim = _get_claim_or_404(db, claim_id, current_user.organization_id)
    for document in claim.documents:
        if document.ocr_status:
            continue
        ocr_result = extract_text_from_file(document.path, document.content_type)
        document.extracted_text = ocr_result.extracted_text
        document.ocr_status = ocr_result.ocr_status
        document.ocr_error = ocr_result.ocr_error
    db.flush()

    extracted_fields = extract_claim_fields_from_documents(
        [document.extracted_text or "" for document in claim.documents]
    )
    claim, results = validate_claim(db, claim, extracted_fields)
    write_audit_log(db, current_user, "claim.validated", "claim", claim.id)
    db.commit()
    return validation_payload(claim, extracted_fields, results)


@router.post("/{claim_id}/review", response_model=ReviewerDecisionRead)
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
