import re
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


class PasswordPolicyError(ValueError):
    pass


def create_access_token(
    subject: str | int,
    expires_delta: timedelta | None = None,
    purpose: str = "access",
) -> str:
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode: dict[str, Any] = {"sub": str(subject), "exp": expire, "purpose": purpose}
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("purpose", "access") != "access":
            return None
        return payload.get("sub")
    except JWTError:
        return None


def decode_token(token: str, purpose: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("purpose", "access") != purpose:
            return None
        return payload.get("sub")
    except JWTError:
        return None


def validate_password_policy(password: str) -> None:
    if len(password) < 6:
        raise PasswordPolicyError("Password must be at least 6 characters long")
    if not re.search(r"[A-Z]", password):
        raise PasswordPolicyError("Password must include at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        raise PasswordPolicyError("Password must include at least one lowercase letter")
    if not re.search(r"\d", password):
        raise PasswordPolicyError("Password must include at least one number")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise PasswordPolicyError("Password must include at least one special character")
