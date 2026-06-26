from datetime import date

from pydantic import BaseModel, Field

from app.schemas.base import TimestampedSchema


class PatientBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    member_id: str = Field(min_length=1, max_length=64)


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    date_of_birth: date | None = None
    member_id: str | None = Field(default=None, min_length=1, max_length=64)


class PatientRead(PatientBase, TimestampedSchema):
    id: int
    organization_id: int
