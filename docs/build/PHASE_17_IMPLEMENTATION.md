# Phase 17 Implementation — Internal Authentication & Access Control

## Status

Signed off — see [PHASE_17_SIGNOFF.md](PHASE_17_SIGNOFF.md).

## Summary

Phase 17 adds **internal Bearer token authentication** behind `REQUIRE_AUTH=false` by default. When enabled, routes enforce role-based access per [ACCESS_CONTROL_MATRIX.md](../security/ACCESS_CONTROL_MATRIX.md). Scoring, ranking, `/ranked` shapes, preview flags, and export guard behaviour are unchanged.

## Config flags (defaults)

| Flag | Default |
|------|---------|
| `ENVIRONMENT` | `local` |
| `REQUIRE_AUTH` | `false` |
| `AUTH_MODE` | `disabled` |
| `INTERNAL_API_TOKEN` | unset |
| `INTERNAL_API_TOKEN_ROLE` | `internal_researcher` |
| `INTERNAL_API_TOKENS_JSON` | unset |
| `AUTH_BYPASS_LOCAL_ONLY` | `true` |

Staging/production: `validate_runtime()` fails if `REQUIRE_AUTH=false` or `AUTH_MODE=disabled`.

## Backend modules

| Path | Role |
|------|------|
| `app/auth/roles.py` | Role definitions and role sets |
| `app/auth/principal.py` | `Principal` dataclass |
| `app/auth/tokens.py` | Token→role map (no secret logging) |
| `app/auth/dependencies.py` | FastAPI deps, 401/403, audit logger |
| `app/core/config.py` | Auth settings + fail-closed validation |

## Route guards

- `GET /api/health` — unauthenticated
- `POST /api/runs`, `POST /api/runs/phase2` — run create roles
- Phase 2 read routes + run detail/agents — read roles
- `GET /api/evidence/preview`, `GET .../evidence-v2-preview` — preview roles (+ existing preview flag)
- `POST .../pilot-upload` — `developer_admin` when pilot enabled

## Frontend (minimal)

- `NEXT_PUBLIC_REQUIRE_AUTH=false` default
- `lib/authToken.ts` — sessionStorage Bearer header
- `components/InternalAuthPanel.tsx` — local token entry
- Runs page access-denied + hide run buttons for read-only / missing token
- Evidence page hides v2 preview panel for read-only role hint

## Tests

`backend/tests/test_auth_access.py` — AUTH-001–AUTH-015 (+ health/defaults)

`frontend/tests/AuthGating.test.tsx` — AUTH-014

## Explicit non-changes

- No scoring/ranking/migration changes
- No OAuth/JWT/SSO
- Preview and export guards remain default-off
