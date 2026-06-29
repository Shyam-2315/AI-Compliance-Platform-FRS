from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.base import TimestampedSchema


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    contact_number: str | None = None
    contact_person_first_name: str = Field(min_length=1, max_length=100)
    contact_person_last_name: str = Field(min_length=1, max_length=100)
    state: str | None = None
    city: str | None = None
    zip_code: str | None = None
    address: str | None = None


class PublicOrganizationRegistrationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    contact_number: str = Field(min_length=1, max_length=40)
    contact_person_first_name: str = Field(min_length=1, max_length=100)
    contact_person_last_name: str = Field(min_length=1, max_length=100)
    state: str = Field(min_length=1, max_length=80)
    city: str = Field(min_length=1, max_length=120)
    zip_code: str = Field(min_length=1, max_length=20)
    address: str = Field(min_length=1, max_length=255)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    contact_number: str | None = None
    contact_person_first_name: str | None = None
    contact_person_last_name: str | None = None
    state: str | None = None
    city: str | None = None
    zip_code: str | None = None
    address: str | None = None
    status: str | None = None
    invitation_status: str | None = None


class OrganizationRead(TimestampedSchema):
    id: int
    code: str | None = None
    name: str
    email: str | None = None
    contact_number: str | None = None
    contact_person_first_name: str | None = None
    contact_person_last_name: str | None = None
    state: str | None = None
    city: str | None = None
    zip_code: str | None = None
    address: str | None = None
    status: str
    invitation_status: str


class PublicOrganizationRegistrationResponse(BaseModel):
    organization_id: int
    organization_name: str
    status: str
    invitation_status: str
    message: str


class UserCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    contact_number: str | None = None
    role_id: int


class UserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    contact_number: str | None = None
    role_id: int | None = None
    status: str | None = None
    invitation_status: str | None = None


class TeamUserRead(TimestampedSchema):
    id: int
    first_name: str | None = None
    last_name: str | None = None
    email: str
    contact_number: str | None = None
    role_id: int | None = None
    role: str
    status: str
    invitation_status: str
    organization_id: int


class RoleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str | None = None
    permission_ids: list[int] = Field(default_factory=list)


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = None
    status: str | None = None
    permission_ids: list[int] | None = None


class PermissionRead(TimestampedSchema):
    id: int
    module: str
    action: str
    code: str


class RoleRead(TimestampedSchema):
    id: int
    organization_id: int | None = None
    name: str
    description: str | None = None
    status: str
    is_system_role: bool
    permissions: list[PermissionRead] = Field(default_factory=list)


class AuditLogRead(TimestampedSchema):
    id: int
    organization_id: int | None = None
    actor_user_id: int | None = None
    actor_email: str | None = None
    action: str
    module: str | None = None
    entity_type: str
    entity_id: str
    details: str | None = None
    ip_address: str | None = None
    created_at: datetime
