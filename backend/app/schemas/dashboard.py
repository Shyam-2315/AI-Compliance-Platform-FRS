from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_claims: int
    passed_claims: int
    failed_claims: int
    pending_claims: int
    average_compliance_score: float
    total_providers: int
    total_patients: int
