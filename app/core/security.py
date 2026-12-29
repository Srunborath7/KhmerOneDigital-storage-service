from uuid import UUID

import jwt
from pydantic import BaseModel

from app.core.config import settings
from app.core.enum import AccountRole, TokenType
from app.core.exceptions import AuthenticationError
from app.core.lib.translate import get_translation


class TokenPayload(BaseModel):
    """Decoded JWT claims issued by KhmerOneDigital-auth-service."""

    sub: UUID
    role: AccountRole
    company_code: str | None = None
    permissions: list[str] = []
    type: TokenType
    exp: int
    iat: int


def decode_access_token(token: str) -> TokenPayload:
    """Decode and validate an access JWT issued by auth-service."""
    try:
        raw_payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        payload = TokenPayload(**raw_payload)
    except jwt.ExpiredSignatureError:
        raise AuthenticationError(get_translation("invalid_token"))
    except (jwt.PyJWTError, ValueError):
        raise AuthenticationError(get_translation("invalid_token"))

    if payload.type != TokenType.ACCESS:
        raise AuthenticationError(get_translation("invalid_token"))
    return payload
