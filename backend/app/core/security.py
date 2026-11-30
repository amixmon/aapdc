from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any, Literal
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings
from app.core.exceptions import AuthenticationError

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("banklytics-invalid-login-placeholder")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    return password_hash.verify(password, encoded_hash)


def hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def create_token(
    *,
    subject: UUID,
    token_type: Literal["access", "refresh"],
    settings: Settings,
    roles: list[str] | None = None,
) -> tuple[str, UUID, datetime]:
    issued_at = datetime.now(UTC)
    expires_at = issued_at + (
        timedelta(minutes=settings.access_token_ttl_minutes)
        if token_type == "access"
        else timedelta(days=settings.refresh_token_ttl_days)
    )
    token_id = uuid4()
    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(token_id),
        "type": token_type,
        "iat": issued_at,
        "exp": expires_at,
    }
    if roles is not None:
        payload["roles"] = roles

    encoded = jwt.encode(
        payload,
        settings.app_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return encoded, token_id, expires_at


def decode_token(
    token: str,
    *,
    expected_type: Literal["access", "refresh"],
    settings: Settings,
) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.app_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "jti", "type", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError("The token is invalid or has expired") from exc

    if payload.get("type") != expected_type:
        raise AuthenticationError("The token type is invalid")
    return payload
