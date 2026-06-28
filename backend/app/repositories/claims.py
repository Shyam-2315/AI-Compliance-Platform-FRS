from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Claim
from app.repositories.base import BaseRepository


class ClaimRepository(BaseRepository[Claim]):
    model = Claim

    def get_detail(self, claim_id: int, organization_id: int) -> Claim | None:
        return self.db.scalar(
            select(Claim)
            .options(
                selectinload(Claim.documents),
                selectinload(Claim.rule_results),
                selectinload(Claim.reviewer_decisions),
                selectinload(Claim.ai_findings),
                selectinload(Claim.provider),
                selectinload(Claim.patient),
            )
            .where(Claim.id == claim_id, Claim.organization_id == organization_id)
        )

    def __init__(self, db: Session):
        super().__init__(db)
