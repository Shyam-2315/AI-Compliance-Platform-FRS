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
    from app.models.rbac import Role
    from app.models.user import User


class Organization(TimestampMixin, Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    code: Mapped[str | None] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(320))
    contact_number: Mapped[str | None] = mapped_column(String(40))
    contact_person_first_name: Mapped[str | None] = mapped_column(String(100))
    contact_person_last_name: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(80))
    city: Mapped[str | None] = mapped_column(String(120))
    zip_code: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    invitation_status: Mapped[str] = mapped_column(String(20), default="ACCEPTED", nullable=False)

    users: Mapped[list[User]] = relationship(back_populates="organization")
    providers: Mapped[list[Provider]] = relationship(back_populates="organization")
    patients: Mapped[list[Patient]] = relationship(back_populates="organization")
    claims: Mapped[list[Claim]] = relationship(back_populates="organization")
    roles: Mapped[list[Role]] = relationship(back_populates="organization")
