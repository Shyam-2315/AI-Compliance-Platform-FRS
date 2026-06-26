from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.claim import Claim
    from app.models.patient import Patient
    from app.models.provider import Provider
    from app.models.user import User


class Organization(TimestampMixin, Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    users: Mapped[list[User]] = relationship(back_populates="organization")
    providers: Mapped[list[Provider]] = relationship(back_populates="organization")
    patients: Mapped[list[Patient]] = relationship(back_populates="organization")
    claims: Mapped[list[Claim]] = relationship(back_populates="organization")
