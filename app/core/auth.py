import secrets
from typing import Callable, Optional

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.enum import AccountRole
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.lib.translate import get_translation
from app.core.security import TokenPayload, decode_access_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> TokenPayload:
    """Validate the Bearer JWT and return its decoded claims."""
    if credentials is None:
        raise AuthenticationError(get_translation("app_token_required"))
    return decode_access_token(credentials.credentials)


async def get_current_company_code(
    payload: TokenPayload = Depends(get_current_user),
) -> str:
    """Return the caller's `company_code` from the signed JWT.

    Every stored file is scoped to `company_code`. Taking it exclusively from
    the JWT prevents callers from accessing another company's files.
    """
    if not payload.company_code:
        raise AuthorizationError(get_translation("unauthorized_access"))
    return payload.company_code


async def get_current_user_id(
    payload: TokenPayload = Depends(get_current_user),
) -> str:
    """Return the caller's account UUID as a string for `uploaded_by`."""
    return str(payload.sub)


def require_permission(codename: str) -> Callable:
    """Dependency factory checking that the JWT carries `codename` (Super Admins bypass)."""

    async def _check(
        payload: TokenPayload = Depends(get_current_user),
    ) -> TokenPayload:
        if payload.role == AccountRole.SUPER_ADMIN:
            return payload
        if codename not in payload.permissions:
            raise AuthorizationError(get_translation("unauthorized_access"))
        return payload

    return _check


async def verify_internal_api_key(
    x_internal_api_key: Optional[str] = Header(None, alias="X-Internal-API-Key"),
) -> None:
    """Guard for /internal endpoints: only trusted services hold this key."""
    if not x_internal_api_key or not secrets.compare_digest(
        x_internal_api_key, settings.INTERNAL_API_KEY
    ):
        raise AuthenticationError(get_translation("invalid_api_key"))
