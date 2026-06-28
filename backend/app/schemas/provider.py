from pydantic import BaseModel, Field

from app.schemas.base import TimestampedSchema


class ProviderBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    npi: str = Field(min_length=1, max_length=20)
    license_number: str = Field(min_length=1, max_length=64)
    license_type: str | None = Field(default=None, max_length=80)
    license_state: str = Field(min_length=2, max_length=2)
    specialty: str | None = Field(default=None, max_length=255)
    is_active: bool = True


class ProviderCreate(ProviderBase):
    pass


class ProviderUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    npi: str | None = Field(default=None, min_length=1, max_length=20)
    license_number: str | None = Field(default=None, min_length=1, max_length=64)
    license_type: str | None = Field(default=None, max_length=80)
    license_state: str | None = Field(default=None, min_length=2, max_length=2)
    specialty: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None


class ProviderRead(ProviderBase, TimestampedSchema):
    id: int
    organization_id: int
