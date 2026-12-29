from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from app.core.config import settings
from app.core.enum import AccountRole, TokenType
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token


def make_token(
    *,
    role: AccountRole = AccountRole.USER,
    company_code: str | None = "KOD001",
    permissions: list[str] | None = None,
    token_type: TokenType = TokenType.ACCESS,
    exp_offset_seconds: int = 300,
    secret: str | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(uuid4()),
        "role": role.value,
        "company_code": company_code,
        "permissions": permissions or [],
        "type": token_type.value,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=exp_offset_seconds)).timestamp()),
    }
    return jwt.encode(
        payload,
        secret or settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


@pytest.mark.unit
def test_decode_valid_access_token():
    token = make_token(company_code="COMP_A", permissions=["storage.view"])
    payload = decode_access_token(token)
    assert payload.company_code == "COMP_A"
    assert payload.permissions == ["storage.view"]
    assert payload.type == TokenType.ACCESS


@pytest.mark.unit
def test_reject_refresh_token():
    token = make_token(token_type=TokenType.REFRESH)
    with pytest.raises(AuthenticationError):
        decode_access_token(token)


@pytest.mark.unit
def test_reject_expired_token():
    token = make_token(exp_offset_seconds=-10)
    with pytest.raises(AuthenticationError):
        decode_access_token(token)


@pytest.mark.unit
def test_reject_wrong_secret():
    token = make_token(secret="wrong-secret-key")
    with pytest.raises(AuthenticationError):
        decode_access_token(token)
