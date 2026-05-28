"""Token-to-role resolution (no logging of secrets)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from app.auth.roles import Role, parse_role

if TYPE_CHECKING:
    from app.core.config import Settings


def build_token_role_map(settings: Settings) -> dict[str, Role]:
    """Map raw bearer token string to role. Empty when auth not configured."""
    mapping: dict[str, Role] = {}
    if settings.internal_api_tokens_json:
        try:
            raw = json.loads(settings.internal_api_tokens_json)
        except json.JSONDecodeError as e:
            raise ValueError("INTERNAL_API_TOKENS_JSON is not valid JSON") from e
        if not isinstance(raw, dict):
            raise ValueError("INTERNAL_API_TOKENS_JSON must be a JSON object")
        for token, role_name in raw.items():
            if not token or not isinstance(token, str):
                raise ValueError("INTERNAL_API_TOKENS_JSON keys must be non-empty strings")
            mapping[token] = parse_role(str(role_name))

    if settings.internal_api_token:
        role = parse_role(settings.internal_api_token_role)
        mapping[settings.internal_api_token] = role

    return mapping


def resolve_role(settings: Settings, token: str) -> Role | None:
    return build_token_role_map(settings).get(token)
