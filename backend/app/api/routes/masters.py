import csv
from io import StringIO
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import or_, select

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import BhsMatrixRecord, CptCredentialMapping
from app.schemas.masters import (
    BhsMatrixCreate,
    BhsMatrixRead,
    BhsMatrixUpdate,
    CptCredentialCreate,
    CptCredentialRead,
    CptCredentialUpdate,
    ImportErrorDetail,
    ImportSummary,
)
from app.services.audit import write_audit_log

router = APIRouter()

BHS_FIELDS = [
    "bhs_id",
    "service_category",
    "service",
    "proc_code",
    "mod1",
    "mod2",
    "mod3",
    "mod4",
    "allowed_places_of_service",
    "icd10",
    "status",
]
CPT_FIELDS = ["license", "cpt_code", "service_description", "status"]
CSV_FILE = File(...)


@router.get(
    "/bhs-matrix",
    response_model=list[BhsMatrixRead],
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def list_bhs_matrix(
    db: DbSession,
    keyword: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[BhsMatrixRecord]:
    query = select(BhsMatrixRecord)
    query = _apply_bhs_filters(query, keyword, status_filter)
    return list(db.scalars(query.order_by(BhsMatrixRecord.id).offset(offset).limit(limit)))


@router.post(
    "/bhs-matrix",
    response_model=BhsMatrixRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("MASTERS", "ADD"))],
)
async def create_bhs_record(
    payload: BhsMatrixCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> BhsMatrixRecord:
    if db.scalar(select(BhsMatrixRecord).where(BhsMatrixRecord.bhs_id == payload.bhs_id)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="BHS ID already exists")
    record = BhsMatrixRecord(**payload.model_dump())
    db.add(record)
    db.flush()
    write_audit_log(
        db,
        current_user,
        "bhs_matrix.created",
        "bhs_matrix",
        record.id,
        module="MASTERS",
    )
    db.commit()
    db.refresh(record)
    return record


@router.get(
    "/bhs-matrix/{record_id:int}",
    response_model=BhsMatrixRead,
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def get_bhs_record(record_id: int, db: DbSession) -> BhsMatrixRecord:
    return _bhs_or_404(db, record_id)


@router.patch(
    "/bhs-matrix/{record_id:int}",
    response_model=BhsMatrixRead,
    dependencies=[Depends(require_permission("MASTERS", "EDIT"))],
)
async def update_bhs_record(
    record_id: int,
    payload: BhsMatrixUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> BhsMatrixRecord:
    record = _bhs_or_404(db, record_id)
    data = payload.model_dump(exclude_unset=True)
    if "bhs_id" in data and data["bhs_id"] != record.bhs_id:
        duplicate = db.scalar(
            select(BhsMatrixRecord).where(BhsMatrixRecord.bhs_id == data["bhs_id"])
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="BHS ID already exists",
            )
    for key, value in data.items():
        setattr(record, key, value)
    write_audit_log(
        db,
        current_user,
        "bhs_matrix.updated",
        "bhs_matrix",
        record.id,
        module="MASTERS",
    )
    db.commit()
    db.refresh(record)
    return record


@router.delete(
    "/bhs-matrix/{record_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("MASTERS", "DELETE"))],
)
async def delete_bhs_record(
    record_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    record = _bhs_or_404(db, record_id)
    record.status = "INACTIVE"
    write_audit_log(
        db,
        current_user,
        "bhs_matrix.deleted",
        "bhs_matrix",
        record.id,
        module="MASTERS",
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/bhs-matrix/import",
    response_model=ImportSummary,
    dependencies=[Depends(require_permission("MASTERS", "ADD"))],
)
async def import_bhs_matrix(
    db: DbSession,
    current_user: CurrentUser,
    file: UploadFile = CSV_FILE,
) -> ImportSummary:
    rows = await _csv_rows(file, BHS_FIELDS)
    existing_ids = set(db.scalars(select(BhsMatrixRecord.bhs_id)).all())
    seen_ids: set[str] = set()
    summary = ImportSummary(total_rows=len(rows), imported_rows=0, failed_rows=0, errors=[])
    for index, row in enumerate(rows, start=2):
        try:
            payload = BhsMatrixCreate(**_normalized_row(row, BHS_FIELDS, default_status=True))
            if payload.bhs_id in existing_ids or payload.bhs_id in seen_ids:
                raise ValueError(f"Duplicate BHS ID: {payload.bhs_id}")
            db.add(BhsMatrixRecord(**payload.model_dump()))
            seen_ids.add(payload.bhs_id)
            summary.imported_rows += 1
        except Exception as exc:
            summary.failed_rows += 1
            summary.errors.append(ImportErrorDetail(row=index, error=str(exc)))
    write_audit_log(
        db,
        current_user,
        "bhs_matrix.imported",
        "bhs_matrix",
        "import",
        details=f"Imported {summary.imported_rows}; failed {summary.failed_rows}",
        module="MASTERS",
    )
    db.commit()
    return summary


@router.get(
    "/bhs-matrix/export",
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def export_bhs_matrix(
    db: DbSession,
    current_user: CurrentUser,
    keyword: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
) -> Response:
    query = _apply_bhs_filters(select(BhsMatrixRecord), keyword, status_filter)
    records = list(db.scalars(query.order_by(BhsMatrixRecord.id)))
    write_audit_log(
        db,
        current_user,
        "bhs_matrix.exported",
        "bhs_matrix",
        "export",
        module="MASTERS",
    )
    db.commit()
    return _csv_response(BHS_FIELDS, records, "bhs_matrix.csv")


@router.get(
    "/bhs-matrix/sample-file",
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def bhs_sample_file() -> Response:
    return _csv_response(BHS_FIELDS, [], "bhs_matrix_sample.csv")


@router.get(
    "/cpt-credentials",
    response_model=list[CptCredentialRead],
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def list_cpt_credentials(
    db: DbSession,
    keyword: str | None = None,
    license_filter: str | None = Query(default=None, alias="license"),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[CptCredentialMapping]:
    query = select(CptCredentialMapping)
    query = _apply_cpt_filters(query, keyword, license_filter, status_filter)
    return list(db.scalars(query.order_by(CptCredentialMapping.id).offset(offset).limit(limit)))


@router.post(
    "/cpt-credentials",
    response_model=CptCredentialRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("MASTERS", "ADD"))],
)
async def create_cpt_credential(
    payload: CptCredentialCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> CptCredentialMapping:
    _assert_unique_cpt_mapping(db, payload.license, payload.cpt_code)
    mapping = CptCredentialMapping(**payload.model_dump())
    db.add(mapping)
    db.flush()
    write_audit_log(
        db,
        current_user,
        "cpt_credential.created",
        "cpt_credential",
        mapping.id,
        module="MASTERS",
    )
    db.commit()
    db.refresh(mapping)
    return mapping


@router.get(
    "/cpt-credentials/{mapping_id:int}",
    response_model=CptCredentialRead,
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def get_cpt_credential(mapping_id: int, db: DbSession) -> CptCredentialMapping:
    return _cpt_or_404(db, mapping_id)


@router.patch(
    "/cpt-credentials/{mapping_id:int}",
    response_model=CptCredentialRead,
    dependencies=[Depends(require_permission("MASTERS", "EDIT"))],
)
async def update_cpt_credential(
    mapping_id: int,
    payload: CptCredentialUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> CptCredentialMapping:
    mapping = _cpt_or_404(db, mapping_id)
    data = payload.model_dump(exclude_unset=True)
    license_value = data.get("license", mapping.license)
    cpt_code = data.get("cpt_code", mapping.cpt_code)
    duplicate = db.scalar(
        select(CptCredentialMapping).where(
            CptCredentialMapping.license == license_value,
            CptCredentialMapping.cpt_code == cpt_code,
            CptCredentialMapping.id != mapping.id,
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="License and CPT code mapping already exists",
        )
    for key, value in data.items():
        setattr(mapping, key, value)
    write_audit_log(
        db,
        current_user,
        "cpt_credential.updated",
        "cpt_credential",
        mapping.id,
        module="MASTERS",
    )
    db.commit()
    db.refresh(mapping)
    return mapping


@router.delete(
    "/cpt-credentials/{mapping_id:int}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("MASTERS", "DELETE"))],
)
async def delete_cpt_credential(
    mapping_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    mapping = _cpt_or_404(db, mapping_id)
    mapping.status = "INACTIVE"
    write_audit_log(
        db,
        current_user,
        "cpt_credential.deleted",
        "cpt_credential",
        mapping.id,
        module="MASTERS",
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/cpt-credentials/import",
    response_model=ImportSummary,
    dependencies=[Depends(require_permission("MASTERS", "ADD"))],
)
async def import_cpt_credentials(
    db: DbSession,
    current_user: CurrentUser,
    file: UploadFile = CSV_FILE,
) -> ImportSummary:
    rows = await _csv_rows(file, CPT_FIELDS)
    existing = {
        (license_value.upper(), cpt_code)
        for license_value, cpt_code in db.execute(
            select(CptCredentialMapping.license, CptCredentialMapping.cpt_code)
        )
    }
    seen: set[tuple[str, str]] = set()
    summary = ImportSummary(total_rows=len(rows), imported_rows=0, failed_rows=0, errors=[])
    for index, row in enumerate(rows, start=2):
        try:
            payload = CptCredentialCreate(**_normalized_row(row, CPT_FIELDS, default_status=True))
            key = (payload.license, payload.cpt_code)
            if key in existing or key in seen:
                raise ValueError(
                    f"Duplicate license+CPT mapping: {payload.license} {payload.cpt_code}"
                )
            db.add(CptCredentialMapping(**payload.model_dump()))
            seen.add(key)
            summary.imported_rows += 1
        except Exception as exc:
            summary.failed_rows += 1
            summary.errors.append(ImportErrorDetail(row=index, error=str(exc)))
    write_audit_log(
        db,
        current_user,
        "cpt_credential.imported",
        "cpt_credential",
        "import",
        details=f"Imported {summary.imported_rows}; failed {summary.failed_rows}",
        module="MASTERS",
    )
    db.commit()
    return summary


@router.get(
    "/cpt-credentials/export",
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def export_cpt_credentials(
    db: DbSession,
    current_user: CurrentUser,
    keyword: str | None = None,
    license_filter: str | None = Query(default=None, alias="license"),
    status_filter: str | None = Query(default=None, alias="status"),
) -> Response:
    query = _apply_cpt_filters(select(CptCredentialMapping), keyword, license_filter, status_filter)
    records = list(db.scalars(query.order_by(CptCredentialMapping.id)))
    write_audit_log(
        db,
        current_user,
        "cpt_credential.exported",
        "cpt_credential",
        "export",
        module="MASTERS",
    )
    db.commit()
    return _csv_response(CPT_FIELDS, records, "cpt_credentials.csv")


@router.get(
    "/cpt-credentials/sample-file",
    dependencies=[Depends(require_permission("MASTERS", "VIEW"))],
)
async def cpt_sample_file() -> Response:
    return _csv_response(CPT_FIELDS, [], "cpt_credentials_sample.csv")


def _apply_bhs_filters(query: Any, keyword: str | None, status_filter: str | None) -> Any:
    if keyword:
        pattern = f"%{keyword}%"
        query = query.where(
            or_(
                BhsMatrixRecord.bhs_id.ilike(pattern),
                BhsMatrixRecord.service_category.ilike(pattern),
                BhsMatrixRecord.service.ilike(pattern),
                BhsMatrixRecord.proc_code.ilike(pattern),
                BhsMatrixRecord.icd10.ilike(pattern),
                BhsMatrixRecord.allowed_places_of_service.ilike(pattern),
            )
        )
    if status_filter:
        query = query.where(BhsMatrixRecord.status == status_filter.upper())
    return query


def _apply_cpt_filters(
    query: Any,
    keyword: str | None,
    license_filter: str | None,
    status_filter: str | None,
) -> Any:
    if keyword:
        pattern = f"%{keyword}%"
        query = query.where(
            or_(
                CptCredentialMapping.license.ilike(pattern),
                CptCredentialMapping.cpt_code.ilike(pattern),
                CptCredentialMapping.service_description.ilike(pattern),
            )
        )
    if license_filter:
        query = query.where(CptCredentialMapping.license == license_filter.upper())
    if status_filter:
        query = query.where(CptCredentialMapping.status == status_filter.upper())
    return query


def _bhs_or_404(db: DbSession, record_id: int) -> BhsMatrixRecord:
    record = db.get(BhsMatrixRecord, record_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="BHS matrix record not found",
        )
    return record


def _cpt_or_404(db: DbSession, mapping_id: int) -> CptCredentialMapping:
    mapping = db.get(CptCredentialMapping, mapping_id)
    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="CPT credential mapping not found",
        )
    return mapping


def _assert_unique_cpt_mapping(db: DbSession, license_value: str, cpt_code: str) -> None:
    duplicate = db.scalar(
        select(CptCredentialMapping).where(
            CptCredentialMapping.license == license_value,
            CptCredentialMapping.cpt_code == cpt_code,
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="License and CPT code mapping already exists",
        )


async def _csv_rows(file: UploadFile, required_fields: list[str]) -> list[dict[str, str]]:
    content = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(StringIO(content))
    if reader.fieldnames is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV header is required",
        )
    missing = [field for field in required_fields if field not in reader.fieldnames]
    optional_status_only = missing == ["status"]
    if missing and not optional_status_only:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required columns: {', '.join(missing)}",
        )
    return [dict(row) for row in reader]


def _normalized_row(
    row: dict[str, str | None],
    fields: list[str],
    *,
    default_status: bool = False,
) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for field in fields:
        value = (row.get(field) or "").strip()
        if field == "status" and not value and default_status:
            value = "ACTIVE"
        normalized[field] = value
    return normalized


def _csv_response(fields: list[str], records: list[Any], filename: str) -> Response:
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for record in records:
        writer.writerow({field: getattr(record, field) for field in fields})
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
