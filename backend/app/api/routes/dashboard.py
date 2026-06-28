from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import Claim, Patient, Provider
from app.schemas.dashboard import DashboardSummary

router = APIRouter()


@router.get(
    "/summary",
    response_model=DashboardSummary,
    dependencies=[Depends(require_permission("DASHBOARD", "VIEW"))],
)
async def dashboard_summary(db: DbSession, current_user: CurrentUser) -> DashboardSummary:
    claim_counts = db.execute(
        select(
            func.count(Claim.id),
            func.sum(case((Claim.status == "passed", 1), else_=0)),
            func.sum(case((Claim.status == "failed", 1), else_=0)),
            func.sum(case((Claim.status == "pending", 1), else_=0)),
            func.coalesce(func.avg(Claim.compliance_score), 0),
        ).where(Claim.organization_id == current_user.organization_id)
    ).one()
    total_providers = db.scalar(
        select(func.count(Provider.id)).where(
            Provider.organization_id == current_user.organization_id
        )
    )
    total_patients = db.scalar(
        select(func.count(Patient.id)).where(
            Patient.organization_id == current_user.organization_id
        )
    )
    return DashboardSummary(
        total_claims=claim_counts[0] or 0,
        passed_claims=claim_counts[1] or 0,
        failed_claims=claim_counts[2] or 0,
        pending_claims=claim_counts[3] or 0,
        average_compliance_score=round(float(claim_counts[4] or 0), 2),
        total_providers=total_providers or 0,
        total_patients=total_patients or 0,
    )
