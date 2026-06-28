from sqlalchemy import String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class BhsMatrixRecord(TimestampMixin, Base):
    __tablename__ = "bhs_matrix_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    bhs_id: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    service_category: Mapped[str] = mapped_column(String(255), nullable=False)
    service: Mapped[str] = mapped_column(String(255), nullable=False)
    proc_code: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    mod1: Mapped[str | None] = mapped_column(String(20))
    mod2: Mapped[str | None] = mapped_column(String(20))
    mod3: Mapped[str | None] = mapped_column(String(20))
    mod4: Mapped[str | None] = mapped_column(String(20))
    allowed_places_of_service: Mapped[str] = mapped_column(Text, nullable=False)
    icd10: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)


class CptCredentialMapping(TimestampMixin, Base):
    __tablename__ = "cpt_credential_mappings"
    __table_args__ = (
        UniqueConstraint("license", "cpt_code", name="uq_cpt_credential_license_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    license: Mapped[str] = mapped_column(String(80), nullable=False)
    cpt_code: Mapped[str] = mapped_column(String(5), index=True, nullable=False)
    service_description: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
