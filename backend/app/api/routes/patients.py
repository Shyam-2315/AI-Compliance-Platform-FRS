from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession, require_permission
from app.repositories.patients import PatientRepository
from app.schemas.patient import PatientCreate, PatientRead, PatientUpdate
from app.services.audit import write_audit_log
from app.services.notifications import create_notification

router = APIRouter()


@router.get(
    "",
    response_model=list[PatientRead],
    dependencies=[Depends(require_permission("PATIENTS", "VIEW"))],
)
async def list_patients(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> list:
    return PatientRepository(db).list(current_user.organization_id, skip=skip, limit=limit)


@router.post(
    "",
    response_model=PatientRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("PATIENTS", "ADD"))],
)
async def create_patient(payload: PatientCreate, db: DbSession, current_user: CurrentUser):
    patient = PatientRepository(db).create(
        {**payload.model_dump(), "organization_id": current_user.organization_id}
    )
    write_audit_log(db, current_user, "patient.created", "patient", patient.id)
    create_notification(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        title="Patient added",
        message=f"Patient {patient.first_name} {patient.last_name} was added.",
        type="PATIENT_ADDED",
    )
    db.commit()
    return patient


@router.get(
    "/{patient_id}",
    response_model=PatientRead,
    dependencies=[Depends(require_permission("PATIENTS", "VIEW"))],
)
async def get_patient(patient_id: int, db: DbSession, current_user: CurrentUser):
    patient = PatientRepository(db).get(patient_id, current_user.organization_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return patient


@router.patch(
    "/{patient_id}",
    response_model=PatientRead,
    dependencies=[Depends(require_permission("PATIENTS", "EDIT"))],
)
async def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    repository = PatientRepository(db)
    patient = repository.get(patient_id, current_user.organization_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    patient = repository.update(patient, payload.model_dump(exclude_unset=True))
    write_audit_log(db, current_user, "patient.updated", "patient", patient.id)
    db.commit()
    return patient


@router.delete(
    "/{patient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission("PATIENTS", "DELETE"))],
)
async def delete_patient(patient_id: int, db: DbSession, current_user: CurrentUser) -> Response:
    repository = PatientRepository(db)
    patient = repository.get(patient_id, current_user.organization_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    repository.delete(patient)
    write_audit_log(db, current_user, "patient.deleted", "patient", patient_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
