import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.security import (
    PasswordPolicyError,
    create_access_token,
    decode_token,
    get_password_hash,
    validate_password_policy,
    verify_password,
)
from app.models import AuditLog, MfaCode, PasswordResetToken, User
from app.schemas.auth import (
    ChangePasswordRequest,
    FirstTimePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginResponse,
    MessageResponse,
    MfaResendRequest,
    MfaVerifyRequest,
    ResetPasswordRequest,
    Token,
    UserRead,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/login", response_model=LoginResponse)
async def login(db: DbSession, request: Request) -> LoginResponse:
    email, password = await _login_credentials(request)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, _password_hash(user)):
        _write_auth_audit(db, user, email, "login.failure", "Invalid credentials")
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    _assert_user_can_login(user)

    if not settings.mfa_enabled:
        user.last_login_at = datetime.now(UTC)
        _write_auth_audit(db, user, user.email, "login.success", "Password login succeeded")
        db.commit()
        return LoginResponse(
            access_token=create_access_token(user.id),
            is_first_login=user.is_first_login,
        )

    code, expires_at = _create_mfa_code(db, user)
    _write_auth_audit(
        db,
        user,
        user.email,
        "login.success",
        "Password login succeeded; MFA required",
    )
    db.commit()
    _log_local_secret("MFA OTP", user.email, code)
    return LoginResponse(
        requires_mfa=True,
        mfa_token=_create_mfa_token(user.id),
        mfa_expires_at=expires_at,
        debug_otp=code if _can_return_debug_secret() else None,
        is_first_login=user.is_first_login,
    )


@router.post("/mfa/verify", response_model=Token)
async def verify_mfa(payload: MfaVerifyRequest, db: DbSession) -> Token:
    user = _user_from_mfa_token(db, payload.mfa_token)
    code = _latest_mfa_code(db, user)
    now = datetime.now(UTC)
    if (
        code is None
        or _as_utc(code.expires_at) <= now
        or not verify_password(payload.code, code.code_hash)
    ):
        _write_auth_audit(db, user, user.email, "mfa.failure", "Invalid or expired MFA code")
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired MFA code",
        )
    code.used_at = now
    user.last_login_at = now
    _write_auth_audit(db, user, user.email, "mfa.success", "MFA verification succeeded")
    db.commit()
    return Token(access_token=create_access_token(user.id))


@router.post("/mfa/resend", response_model=LoginResponse)
async def resend_mfa(payload: MfaResendRequest, db: DbSession) -> LoginResponse:
    user = _user_from_mfa_token(db, payload.mfa_token)
    code, expires_at = _create_mfa_code(db, user)
    db.commit()
    _log_local_secret("MFA OTP", user.email, code)
    return LoginResponse(
        requires_mfa=True,
        mfa_token=_create_mfa_token(user.id),
        mfa_expires_at=expires_at,
        debug_otp=code if _can_return_debug_secret() else None,
        is_first_login=user.is_first_login,
    )


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(payload: ForgotPasswordRequest, db: DbSession) -> ForgotPasswordResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    debug_token: str | None = None
    if user is not None and user.status != "DELETED":
        token = secrets.token_urlsafe(32)
        reset = PasswordResetToken(
            user_id=user.id,
            token_hash=get_password_hash(token),
            expires_at=datetime.now(UTC) + timedelta(hours=settings.reset_token_expire_hours),
        )
        db.add(reset)
        _write_auth_audit(db, user, user.email, "password_reset.requested", "Reset token generated")
        db.commit()
        _log_local_secret("Password reset token", user.email, token)
        debug_token = token if _can_return_debug_secret() else None
    return ForgotPasswordResponse(
        message="If the email exists, password reset instructions have been sent.",
        debug_reset_token=debug_token,
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest, db: DbSession) -> MessageResponse:
    _validate_new_password_fields(payload.new_password, payload.confirm_password)
    reset = _find_valid_reset_token(db, payload.token)
    if reset is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    user = db.get(User, reset.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")
    _set_user_password(user, payload.new_password)
    reset.used_at = datetime.now(UTC)
    _write_auth_audit(db, user, user.email, "password_reset.completed", "Password reset completed")
    db.commit()
    return MessageResponse(message="Password reset successfully.")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> MessageResponse:
    if not verify_password(payload.current_password, _password_hash(current_user)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password cannot match current password",
        )
    _validate_new_password_fields(payload.new_password, payload.confirm_password)
    _set_user_password(current_user, payload.new_password)
    _write_auth_audit(
        db,
        current_user,
        current_user.email,
        "password.changed",
        "Password changed by authenticated user",
    )
    db.commit()
    return MessageResponse(message="Password changed successfully. Please log in again.")


@router.post("/first-time-password", response_model=MessageResponse)
async def first_time_password(
    payload: FirstTimePasswordRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> MessageResponse:
    if not current_user.is_first_login:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="First-time password setup is not required for this user",
        )
    _validate_new_password_fields(payload.new_password, payload.confirm_password)
    _set_user_password(current_user, payload.new_password)
    current_user.invitation_status = "ACCEPTED"
    current_user.status = "ACTIVE"
    current_user.is_active = True
    current_user.is_first_login = False
    db.commit()
    return MessageResponse(message="Password setup completed.")


@router.get("/me", response_model=UserRead)
async def me(current_user: CurrentUser) -> User:
    return current_user


async def _login_credentials(request: Request) -> tuple[str, str]:
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        payload = await request.json()
        email = str(payload.get("email") or payload.get("username") or "")
        password = str(payload.get("password") or "")
    else:
        form_data = await request.form()
        email = str(form_data.get("username") or form_data.get("email") or "")
        password = str(form_data.get("password") or "")
    return email, password


def _password_hash(user: User) -> str:
    return user.password_hash or user.hashed_password


def _set_user_password(user: User, password: str) -> None:
    password_hash = get_password_hash(password)
    user.password_hash = password_hash
    user.hashed_password = password_hash


def _assert_user_can_login(user: User) -> None:
    invited_first_login = user.is_first_login and user.invitation_status == "PENDING"
    if (
        not user.is_active
        or user.status == "DELETED"
        or (user.status == "INACTIVE" and not invited_first_login)
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")


def _create_mfa_token(user_id: int) -> str:
    return create_access_token(
        user_id,
        expires_delta=timedelta(seconds=settings.mfa_code_expire_seconds),
        purpose="mfa",
    )


def _user_from_mfa_token(db: DbSession, token: str) -> User:
    user_id = decode_token(token, "mfa")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA session")
    user = db.get(User, int(user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA session")
    _assert_user_can_login(user)
    return user


def _create_mfa_code(db: DbSession, user: User) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    for existing in db.scalars(
        select(MfaCode).where(MfaCode.user_id == user.id, MfaCode.used_at.is_(None))
    ):
        existing.used_at = now
    code = f"{secrets.randbelow(1_000_000):06d}"
    expires_at = now + timedelta(seconds=settings.mfa_code_expire_seconds)
    db.add(MfaCode(user_id=user.id, code_hash=get_password_hash(code), expires_at=expires_at))
    return code, expires_at


def _latest_mfa_code(db: DbSession, user: User) -> MfaCode | None:
    return db.scalar(
        select(MfaCode)
        .where(MfaCode.user_id == user.id, MfaCode.used_at.is_(None))
        .order_by(MfaCode.created_at.desc(), MfaCode.id.desc())
        .limit(1)
    )


def _find_valid_reset_token(db: DbSession, token: str) -> PasswordResetToken | None:
    now = datetime.now(UTC)
    candidates = db.scalars(
        select(PasswordResetToken).where(PasswordResetToken.used_at.is_(None))
    ).all()
    for candidate in candidates:
        if _as_utc(candidate.expires_at) > now and verify_password(token, candidate.token_hash):
            return candidate
    return None


def _validate_new_password_fields(new_password: str, confirm_password: str) -> None:
    if new_password != confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match",
        )
    try:
        validate_password_policy(new_password)
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _can_return_debug_secret() -> bool:
    return settings.debug or settings.environment.lower() in {"local", "development", "dev", "test"}


def _log_local_secret(label: str, email: str, secret: str) -> None:
    logger.warning("%s for %s: %s", label, email, secret)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _write_auth_audit(
    db: DbSession,
    user: User | None,
    email: str,
    action: str,
    details: str,
) -> None:
    db.add(
        AuditLog(
            organization_id=user.organization_id if user else None,
            user_id=user.id if user else None,
            actor_user_id=user.id if user else None,
            actor_email=email,
            action=action,
            module="AUTH",
            entity_type="auth",
            entity_id=str(user.id if user else email),
            details=details,
        )
    )
