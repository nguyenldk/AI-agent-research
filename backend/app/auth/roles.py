"""Internal role identifiers for Phase 17 access control."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    DEVELOPER_ADMIN = "developer_admin"
    INTERNAL_RESEARCHER = "internal_researcher"
    COMPLIANCE_REVIEWER = "compliance_reviewer"
    READ_ONLY_VIEWER = "read_only_viewer"


ALLOWED_ROLES = frozenset(Role)

# Routes that create research runs
RUN_CREATE_ROLES = frozenset({Role.DEVELOPER_ADMIN, Role.INTERNAL_RESEARCHER})

# Read dashboards and artefacts (ranked, dossiers, report, agents, etc.)
READ_ROLES = frozenset(
    {
        Role.READ_ONLY_VIEWER,
        Role.COMPLIANCE_REVIEWER,
        Role.INTERNAL_RESEARCHER,
        Role.DEVELOPER_ADMIN,
    }
)

# Evidence retrieval preview and v2 shadow preview (not read_only_viewer)
PREVIEW_ROLES = frozenset(
    {
        Role.COMPLIANCE_REVIEWER,
        Role.INTERNAL_RESEARCHER,
        Role.DEVELOPER_ADMIN,
    }
)

PILOT_UPLOAD_ROLES = frozenset({Role.DEVELOPER_ADMIN})


def parse_role(value: str) -> Role:
    try:
        return Role(str(value).strip().lower())
    except ValueError as e:
        raise ValueError(f"Unknown role: {value!r}") from e
