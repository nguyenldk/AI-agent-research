"""FastAPI dependencies for internal token authentication."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from app.auth.principal import Principal
from app.auth.roles import (
    PILOT_UPLOAD_ROLES,
    PREVIEW_ROLES,
    READ_ROLES,
    RUN_CREATE_ROLES,
    Role,
)
from app.auth.tokens import resolve_role
from app.core.config import Settings, get_settings

_audit_log = logging.getLogger("audit.auth")


def is_auth_enforced(settings: Settings) -> bool:
    if not settings.require_auth:
        return False
    return settings.auth_mode == "internal_token"


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail={
            "message": "Authentication required.",
            "code": "auth_required",
        },
    )


def _forbidden(required_roles: frozenset[Role]) -> HTTPException:
    return HTTPException(
        status_code=403,
        detail={
            "message": "Insufficient permissions for this resource.",
            "code": "forbidden",
            "required_roles": sorted(r.value for r in required_roles),
        },
    )


def _audit_denied(request: Request, *, reason: str, role: Role | None = None) -> None:
    path = request.url.path
    if role is not None:
        _audit_log.info(
            "auth.forbidden route=%s reason=%s role=%s",
            path,
            reason,
            role.value,
        )
    else:
        _audit_log.info("auth.denied route=%s reason=%s", path, reason)


def _check_roles(
    request: Request,
    principal: Principal | None,
    allowed: frozenset[Role],
) -> Principal | None:
    settings = get_settings()
    if not is_auth_enforced(settings):
        return None
    if principal is None:
        raise _unauthorized()
    if principal.role not in allowed:
        _audit_denied(request, reason="insufficient_role", role=principal.role)
        raise _forbidden(allowed)
    return principal


def get_current_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> Principal | None:
    """
    Return principal when auth is enforced; None when auth is disabled.
    Raises 401 when auth is enforced and credentials are missing/invalid.
    """
    settings = get_settings()
    if not is_auth_enforced(settings):
        return None

    token = _extract_bearer_token(authorization)
    if not token:
        _audit_denied(request, reason="missing_token")
        raise _unauthorized()

    role = resolve_role(settings, token)
    if role is None:
        _audit_denied(request, reason="invalid_token")
        raise _unauthorized()

    _audit_log.info("auth.success route=%s role=%s", request.url.path, role.value)
    return Principal(role=role)


def require_run_create(
    request: Request,
    principal: Annotated[Principal | None, Depends(get_current_principal)],
) -> Principal | None:
    return _check_roles(request, principal, RUN_CREATE_ROLES)


def require_read_access(
    request: Request,
    principal: Annotated[Principal | None, Depends(get_current_principal)],
) -> Principal | None:
    return _check_roles(request, principal, READ_ROLES)


def require_preview_access(
    request: Request,
    principal: Annotated[Principal | None, Depends(get_current_principal)],
) -> Principal | None:
    return _check_roles(request, principal, PREVIEW_ROLES)


def require_pilot_upload(
    request: Request,
    principal: Annotated[Principal | None, Depends(get_current_principal)],
) -> Principal | None:
    return _check_roles(request, principal, PILOT_UPLOAD_ROLES)
