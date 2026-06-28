from pydantic import BaseModel, Field, field_validator

from app.schemas.base import TimestampedSchema


class BhsMatrixBase(BaseModel):
    bhs_id: str = Field(min_length=1, max_length=80)
    service_category: str = Field(min_length=1, max_length=255)
    service: str = Field(min_length=1, max_length=255)
    proc_code: str = Field(min_length=1, max_length=20)
    mod1: str | None = Field(default=None, max_length=20)
    mod2: str | None = Field(default=None, max_length=20)
    mod3: str | None = Field(default=None, max_length=20)
    mod4: str | None = Field(default=None, max_length=20)
    allowed_places_of_service: str = Field(min_length=1)
    icd10: str = Field(min_length=1, max_length=40)
    status: str = Field(default="ACTIVE", pattern="^(ACTIVE|INACTIVE)$")

    @field_validator("bhs_id", "proc_code", "icd10")
    @classmethod
    def normalize_upper(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("allowed_places_of_service")
    @classmethod
    def normalize_places(cls, value: str) -> str:
        return ",".join(part.strip() for part in value.split(",") if part.strip())


class BhsMatrixCreate(BhsMatrixBase):
    pass


class BhsMatrixUpdate(BaseModel):
    bhs_id: str | None = Field(default=None, min_length=1, max_length=80)
    service_category: str | None = Field(default=None, min_length=1, max_length=255)
    service: str | None = Field(default=None, min_length=1, max_length=255)
    proc_code: str | None = Field(default=None, min_length=1, max_length=20)
    mod1: str | None = Field(default=None, max_length=20)
    mod2: str | None = Field(default=None, max_length=20)
    mod3: str | None = Field(default=None, max_length=20)
    mod4: str | None = Field(default=None, max_length=20)
    allowed_places_of_service: str | None = Field(default=None, min_length=1)
    icd10: str | None = Field(default=None, min_length=1, max_length=40)
    status: str | None = Field(default=None, pattern="^(ACTIVE|INACTIVE)$")

    @field_validator("bhs_id", "proc_code", "icd10")
    @classmethod
    def normalize_upper(cls, value: str | None) -> str | None:
        return value.strip().upper() if value is not None else value

    @field_validator("allowed_places_of_service")
    @classmethod
    def normalize_places(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return ",".join(part.strip() for part in value.split(",") if part.strip())


class BhsMatrixRead(BhsMatrixBase, TimestampedSchema):
    id: int


class CptCredentialBase(BaseModel):
    license: str = Field(min_length=1, max_length=80)
    cpt_code: str = Field(min_length=5, max_length=5, pattern=r"^[0-9]{5}$")
    service_description: str = Field(min_length=1, max_length=255)
    status: str = Field(default="ACTIVE", pattern="^(ACTIVE|INACTIVE)$")

    @field_validator("license")
    @classmethod
    def normalize_license(cls, value: str) -> str:
        return value.strip().upper()


class CptCredentialCreate(CptCredentialBase):
    pass


class CptCredentialUpdate(BaseModel):
    license: str | None = Field(default=None, min_length=1, max_length=80)
    cpt_code: str | None = Field(default=None, min_length=5, max_length=5, pattern=r"^[0-9]{5}$")
    service_description: str | None = Field(default=None, min_length=1, max_length=255)
    status: str | None = Field(default=None, pattern="^(ACTIVE|INACTIVE)$")

    @field_validator("license")
    @classmethod
    def normalize_license(cls, value: str | None) -> str | None:
        return value.strip().upper() if value is not None else value


class CptCredentialRead(CptCredentialBase, TimestampedSchema):
    id: int


class ImportErrorDetail(BaseModel):
    row: int
    error: str


class ImportSummary(BaseModel):
    total_rows: int
    imported_rows: int
    failed_rows: int
    errors: list[ImportErrorDetail] = Field(default_factory=list)
