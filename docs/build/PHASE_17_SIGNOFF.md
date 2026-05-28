# Phase 17 Sign-Off — Internal Token Authentication (Foundations Only)

## Purpose

Sign off Phase 17: introduce **internal Bearer token authentication** foundations (configuration + FastAPI dependencies + role gating) **without** changing scientific behavior, scoring, ranking, or customer-facing API shapes for authorized users.

## Scope

- **In scope**
  - Internal token auth (`Authorization: Bearer <token>`) behind `REQUIRE_AUTH`
  - Role model and route-level access control dependencies
  - Fail-closed validation for staging/production-like environments
  - Minimal frontend UI gating + session-only token storage
  - AUTH regression tests (AUTH-001–AUTH-015)
- **Out of scope (explicitly not implemented)**
  - Any changes to scoring, ranking, `canonical_v1`, `total_score`, or `/ranked` payload shape
  - Wiring `evidence_score_v2` into ranking/persistence/customer outputs
  - Enabling preview/export guards by default
  - OAuth/JWT/SSO, user sessions, IdP integration
  - Any LLM integration, scraping, live retrieval as default, pilot loop activation, vector DB, `canonical_v2`, `evidence_adjusted_experimental`
  - DB migrations for users/sessions

## Files created/updated in Phase 17

### Backend auth

- `backend/app/auth/__init__.py`
- `backend/app/auth/roles.py`
- `backend/app/auth/principal.py`
- `backend/app/auth/tokens.py`
- `backend/app/auth/dependencies.py`

### Backend config/startup

- `backend/app/core/config.py`
- `backend/app/main.py`
- `backend/.env.example`

### Backend routes (auth dependencies only; behavior preserved for authorized users)

- `backend/app/api/routes/runs.py`
- `backend/app/api/routes/phase2.py`
- `backend/app/api/routes/evidence.py`
- `backend/app/api/routes/evidence_v2_preview.py`
- `backend/app/api/routes/pilot.py`

### Tests

- `backend/tests/test_auth_access.py` (AUTH-001–AUTH-015)
- `backend/tests/test_phase16_config_defaults.py` (verifies safe defaults include Phase 17 auth defaults)
- REG suites present and passing:
  - `backend/tests/test_reg_v2_batch_a.py`
  - `backend/tests/test_reg_v2_batch_b.py`
  - `backend/tests/test_reg_v2_batch_c.py`
  - `backend/tests/test_reg_v2_batch_d.py`
  - `backend/tests/test_reg_v2_batch_e.py`

### Frontend (internal UI gate only)

- `frontend/lib/authConfig.ts`
- `frontend/lib/authToken.ts`
- `frontend/lib/authRoles.ts`
- `frontend/lib/api.ts`
- `frontend/components/InternalAuthPanel.tsx`
- `frontend/tests/AuthGating.test.tsx`
- `frontend/.env.example`

### Docs

- `docs/build/PHASE_17_PLANNING.md`
- `docs/build/PHASE_17_IMPLEMENTATION.md`

## Auth implementation summary

- **Mechanism**: internal shared token(s) via `Authorization: Bearer <token>`.
- **Token sources**:
  - Single token: `INTERNAL_API_TOKEN` (+ `INTERNAL_API_TOKEN_ROLE`)
  - Multi-token: `INTERNAL_API_TOKENS_JSON` mapping token → role
- **Principal model**: `Principal(role=Role, subject="internal_token")`
- **Audit logging**: `audit.auth` logs **route + reason + role**, and explicitly avoids logging token values.

## Config flags and defaults

Backend (`backend/app/core/config.py`, `backend/.env.example`):

- `ENVIRONMENT=local` (**default**)
- `REQUIRE_AUTH=false` (**default**)
- `AUTH_MODE=disabled` (**default**)
- `AUTH_BYPASS_LOCAL_ONLY=true` (**default**; local-only behavior)
- `ENABLE_EVIDENCE_V2_PREVIEW=false` (**default-off unchanged**)
- `ENABLE_EXPORT_CLAIM_GUARDS=false` (**default-off unchanged**)

Fail-closed validation (prod-like):

- If `ENVIRONMENT in ("staging","production")` and `REQUIRE_AUTH=false` → **startup validation fails**
- If `ENVIRONMENT in ("staging","production")` and `AUTH_MODE="disabled"` → **startup validation fails**
- If `REQUIRE_AUTH=true` and `AUTH_MODE="internal_token"` and no tokens configured → **startup validation fails**
- If `ENVIRONMENT in ("staging","production")` and preview/guards enabled while `REQUIRE_AUTH=false` → **startup validation fails**

Frontend (`frontend/.env.example`):

- `NEXT_PUBLIC_REQUIRE_AUTH=false` (**default**; UI gate only)

## Role/access summary

Roles (`backend/app/auth/roles.py`):

- `developer_admin`
- `internal_researcher`
- `compliance_reviewer`
- `read_only_viewer`

Role constraints (server authoritative):

- **Run creation**: `developer_admin`, `internal_researcher`
- **Read** (ranked, artifacts, run detail, agents): includes `read_only_viewer`
- **Preview** (evidence preview and v2 preview): excludes `read_only_viewer`
- **Pilot upload**: `developer_admin` only (and route mount still requires `ENABLE_PILOT_UPLOAD=true`)

## Route protection summary

When `REQUIRE_AUTH=false` (default local):

- Behavior preserved; no auth required; response shapes unchanged.

When `REQUIRE_AUTH=true` with `AUTH_MODE=internal_token`:

- Missing/invalid bearer token → **401** with consistent structured detail.
- Insufficient role → **403** with consistent structured detail (includes `required_roles`).
- Authorized users receive the **same response bodies** as before (no scoring/ranking changes).

Key routes (server-side enforcement):

- `GET /api/health` remains unauthenticated (liveness only).
- Run creation routes are role-gated.
- Read routes are role-gated.
- Preview routes are role-gated **in addition to** existing feature flags (e.g. v2 preview still 404 when disabled).

## Frontend auth summary

- **Token storage**: `sessionStorage` only (`internal_api_token`).
- **Role**: stored as `sessionStorage` role hint; **UI hint only**. Backend remains authoritative.
- **API client**: attaches `Authorization` header when a token exists; errors do not echo token values.
- **UI**: hides run creation when auth required and no token; hides preview UI based on role hint and flags.

## Audit logging summary

- Logger: `audit.auth`
- Logged fields: route, outcome reason, and role (when present)
- **Not logged**: raw bearer token values (explicitly covered by `AUTH-011`)

## AUTH test map (AUTH-001–AUTH-015)

Implemented in `backend/tests/test_auth_access.py`:

- **AUTH-001**: auth disabled preserves behavior
- **AUTH-002**: missing/invalid token → 401
- **AUTH-003**: researcher can view artifacts
- **AUTH-004**: read-only cannot start runs (403)
- **AUTH-005**: compliance can access guarded artifacts when guards enabled
- **AUTH-006**: preview requires role + preview flag behavior preserved (404 when off)
- **AUTH-007**: export guards + auth path works (researcher can reach routes)
- **AUTH-008/009**: auth does not change `total_score` or ranking order
- **AUTH-010**: `/ranked` shape unchanged for authorized users; no v2 fields
- **AUTH-011**: tokens not logged
- **AUTH-012/013**: production fail-closed
- **AUTH-014**: frontend gating (in `frontend/tests/AuthGating.test.tsx`)
- **AUTH-015**: consistent 401/403 shapes

## Test results

### Backend

Commands:

- `cd backend`
- `alembic upgrade head`
- `pytest -v`

Result (audit run):

- **193 passed, 1 skipped, 1 deselected**

Skipped: `tests/test_reg_v2_batch_d.py::test_reg_v2_048_preview_unaffected` (skipped when preview flag off; enabled coverage exists elsewhere).

### Frontend

Commands:

- `cd frontend`
- `npm run build`
- `npm run lint`
- `npm run typecheck`
- `npm test`

Result (audit run):

- **Build**: success
- **Lint**: 0 warnings/errors
- **Typecheck**: success
- **Tests**: **29 passed**

## Explicit invariants (verified)

- **`canonical_v1` active**
- **`total_score` unchanged**
- **ranking unchanged**
- **`/ranked` unchanged for authorized users**
- **`REQUIRE_AUTH` defaults false**
- **`AUTH_MODE` defaults disabled**
- **`ENVIRONMENT` defaults local**
- **preview remains default-off**
- **export guards remain default-off**
- **`evidence_score_v2` remains internal/shadow-only**
- **no v2 persistence**
- **no guard-result persistence**
- **no LLM**
- **no scraping**
- **no live retrieval as default**
- **no pilot loop activation**
- **no vector DB**
- **no `canonical_v2`**
- **no `evidence_adjusted_experimental`**

## Known notes (non-blocking)

- Shared/internal tokens provide weak per-user accountability (acceptable for internal prototype; not final production posture).
- Frontend role is a UI hint only; server remains authoritative.
- OAuth/JWT/SSO deferred (explicitly out of Phase 17 scope).
- Audit logging is present for auth decisions but is not a full artifact-access audit trail.
- No public deployment is enabled by this phase; staging/production must be configured explicitly and fails closed if misconfigured.
- One skipped test remains in the suite when preview flag is off (expected and covered by enabled-fixture tests).

## Remaining risks before next phase

- Shared-token auth needs operational controls (rotation, storage in secret manager, revocation process).
- Consider network allowlisting/VPN and tighter CORS as defense-in-depth for any internal deployment.
- Expand audit logging for artifact access if accountability requirements increase.

## Final sign-off statement

**PHASE 17 SIGN-OFF PASS WITH NOTES** — Phase 17 internal-token auth foundations are within the approved boundary, preserve scientific outputs/response shapes for authorized users, default to local unauthenticated behavior, and fail closed for staging/production-like configurations.

## Next allowed phase

**Phase 18 planning only** — expected to focus on deployment readiness / internal staging / release gate execution, or another explicitly approved non-scoring scope.

