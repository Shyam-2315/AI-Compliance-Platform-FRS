from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.schemas.base import ORMModel


class Token(ORMModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(ORMModel):
    access_token: str | None = None
    token_type: str = "bearer"
    requires_mfa: bool = False
    mfa_token: str | None = None
    mfa_expires_at: datetime | None = None
    debug_otp: str | None = None
    is_first_login: bool = False


class MfaVerifyRequest(BaseModel):
    mfa_token: str
    code: str


class MfaResendRequest(BaseModel):
    mfa_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    debug_reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str


class FirstTimePasswordRequest(BaseModel):
    new_password: str
    confirm_password: str


class MessageResponse(BaseModel):
    message: str


class UserRead(ORMModel):
    id: int
    organization_id: int
    email: str
    full_name: str
    first_name: str | None = None
    last_name: str | None = None
    role: str = "ADMIN"
    status: str = "ACTIVE"
    is_admin: bool
    is_active: bool
    is_first_login: bool = False
    invitation_status: str = "ACCEPTED"
    last_login_at: datetime | None = None
