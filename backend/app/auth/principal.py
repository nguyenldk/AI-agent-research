"""Authenticated principal (internal token auth)."""

from __future__ import annotations

from dataclasses import dataclass

from app.auth.roles import Role


@dataclass(frozen=True)
class Principal:
    role: Role
    subject: str = "internal_token"
