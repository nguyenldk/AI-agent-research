# AUTH Access Control Test Plan (Phase 17 — Planning)

## Status

Planning only. Tests to be implemented in **Phase 17 implementation** (not started).

## Purpose

Define **AUTH-REG** tests that prove authentication and authorization do not alter scoring, ranking, or authorized response shapes, while blocking unauthorized access when auth is required.

## Relationship to REG-V2

| Suite | Scope |
|-------|-------|
| REG-V2 A/B/C/D/E | Scoring, preview, export guards, ranking invariants |
| AUTH-REG (this plan) | Auth on/off, roles, 401/403, no scoring side effects |

**Sign-off requirement:** All REG-V2 batches **and** AUTH-001–AUTH-015 pass before Phase 17 implementation sign-off.

## Test environment fixtures (planned)

| Fixture | Settings |
|---------|----------|
| `auth_disabled_local` | `ENVIRONMENT=local`, `REQUIRE_AUTH=false`, `AUTH_MODE=disabled` |
| `auth_required_token` | `REQUIRE_AUTH=true`, `AUTH_MODE=internal_token`, test token map |
| `auth_production_fail_closed` | `ENVIRONMENT=production`, `REQUIRE_AUTH=false` → startup error |

Use FastAPI `TestClient` with dependency overrides or env patches consistent with existing `test_reg_v2_*` patterns.

---

## AUTH-REG test cases

### AUTH-001 — Local dev preserves behaviour when auth disabled

**Given:** `ENVIRONMENT=local`, `REQUIRE_AUTH=false`, `AUTH_MODE=disabled`  
**When:** Requests without `Authorization` header to `POST /api/runs`, `GET /api/runs/{id}/ranked`  
**Then:** Same status codes and response shapes as pre-Phase-17 baseline (201/200, no auth headers required)

**Proves:** No regression for default developer workflow.

---

### AUTH-002 — Auth required blocks unauthenticated access

**Given:** `REQUIRE_AUTH=true`, `AUTH_MODE=internal_token`, valid token configured  
**When:** Request without token to `GET /api/runs/{id}/ranked`  
**Then:** **401** with structured `detail` + `code: auth_required`

**When:** Request with invalid token  
**Then:** **401**

---

### AUTH-003 — internal_researcher can view core artefacts

**Given:** Auth required; principal role `internal_researcher`; existing completed run  
**When:** `GET .../ranked`, `GET .../formulas`, `GET .../dossiers`, `GET .../report` with valid token  
**Then:** **200**; response bodies match golden snapshots or structural assertions from REG-V2 (same fields, same `total_score` values)

---

### AUTH-004 — read_only_viewer cannot start runs

**Given:** Auth required; role `read_only_viewer`  
**When:** `POST /api/runs`, `POST /api/runs/phase2`  
**Then:** **403** forbidden

**When:** `GET .../ranked`  
**Then:** **200** allowed

---

### AUTH-005 — compliance_reviewer can access export-guarded artefacts

**Given:** `ENABLE_EXPORT_CLAIM_GUARDS=true`, auth required, role `compliance_reviewer`, run with passing mock artefacts  
**When:** `GET .../report`, `GET .../dossiers/{id}`, `GET .../formulas`  
**Then:** **200** (or **422** only when artefact genuinely fails guard — same as REG-V2 Batch E)

**Proves:** Role can reach guarded routes; guard logic unchanged.

---

### AUTH-006 — evidence_v2_preview requires role and preview flag

**Given:** `ENABLE_EVIDENCE_V2_PREVIEW=false`, auth required  
**When:** `GET .../evidence-v2-preview` with `internal_researcher` token  
**Then:** **404** (flag off unchanged)

**Given:** `ENABLE_EVIDENCE_V2_PREVIEW=true`, auth required  
**When:** No token  
**Then:** **401**

**When:** `read_only_viewer` token (policy: deny preview to read-only)  
**Then:** **403**

**When:** `internal_researcher` token  
**Then:** **200**; body contains disclaimer; no v2 in ranked

---

### AUTH-007 — Export guard enforcement with role when enabled

**Given:** Guards on, auth required, `internal_researcher`, artefact with prohibited claim text  
**When:** `GET .../report`  
**Then:** **422** with export guard detail shape (unchanged from Phase 15)

**Given:** Guards off  
**Then:** Auth still required in staging mode, but no guard validation (200)

---

### AUTH-008 — Auth does not change canonical_v1 total_score

**Given:** Auth required vs disabled; same seed run data  
**When:** Compare `total_score` on ranked ingredients and agent outputs  
**Then:** Identical numeric values

**Maps to:** REG-V2 ranking invariants; no auth branch in scoring engine.

---

### AUTH-009 — Auth does not change ranking order

**Given:** Same as AUTH-008  
**When:** Compare `rank` ordering on `GET .../ranked`  
**Then:** Identical order and ranks

---

### AUTH-010 — /ranked response shape unchanged for authorized users

**Given:** Authorized `read_only_viewer` or `internal_researcher`  
**When:** `GET .../ranked`  
**Then:** Same JSON schema as Phase 15 sign-off (no `evidence_score_v2` field added; no guard headers on ranked)

---

### AUTH-011 — Tokens/secrets are not logged

**Given:** Auth required; logging capture fixture  
**When:** Valid and invalid requests with `Authorization: Bearer <token>`  
**Then:** Log records do not contain raw token or `INTERNAL_API_TOKEN` env value

**Optional:** caplog assertion on `audit.auth` logger.

---

### AUTH-012 — Production-like config fails closed if auth disabled

**Given:** `ENVIRONMENT=production`, `REQUIRE_AUTH=false`  
**When:** Application startup (import `create_app` / lifespan)  
**Then:** Startup fails with clear configuration error (no listening server)

---

### AUTH-013 — Local bypass cannot apply in production

**Given:** `ENVIRONMENT=production`, `AUTH_BYPASS_LOCAL_ONLY=true`, `REQUIRE_AUTH=false`  
**When:** Startup  
**Then:** Fail closed (bypass ignored)

---

### AUTH-014 — Frontend hides unauthorized preview/export controls

**Given:** Frontend test harness (Vitest + Testing Library)  
**When:** `NEXT_PUBLIC_REQUIRE_AUTH=true` and no session token (or `read_only_viewer` role mock)  
**Then:** Evidence v2 preview panel not rendered; run-creation controls hidden for read-only

**When:** Authorized researcher mock + preview flag on  
**Then:** Panel visible with required disclaimer copy

**Note:** Backend AUTH-006 is source of truth; frontend is defence in depth.

---

### AUTH-015 — Denied requests use consistent 401/403 shapes

**Given:** Auth required  
**When:** Missing auth → 401; wrong role → 403  
**Then:** JSON `detail` string present; optional `code` field; no stack traces in body; no internal evidence in error payload

---

## Optional extended tests (P2 — not required for sign-off)

| ID | Description |
|----|-------------|
| AUTH-016 | CORS preflight without auth does not expose run data |
| AUTH-017 | `GET /api/health` remains 200 without auth in all modes |
| AUTH-018 | Token rotation: old token rejected after config change |

---

## CI integration (planned)

| Job | Auth settings |
|-----|---------------|
| `backend-ci.yml` (default) | `REQUIRE_AUTH=false` — existing REG-V2 pass |
| New matrix slice (optional) | `REQUIRE_AUTH=true` + test token — AUTH-REG only |

Do not enable auth by default in PR CI until AUTH module exists.

---

## Implementation file (future)

Planned location: `backend/tests/test_auth_reg.py` (or split by concern).

Markers: `auth_reg`, `auth_required`.

---

## Sign-off mapping

| Criterion | Tests |
|-----------|-------|
| Unauthorized blocked | AUTH-002, AUTH-015 |
| Authorized preserves responses | AUTH-003, AUTH-010 |
| No scoring/ranking change | AUTH-008, AUTH-009 |
| Preview/export policy | AUTH-006, AUTH-007 |
| Fail closed prod | AUTH-012, AUTH-013 |
| No secret logs | AUTH-011 |
| Frontend gating | AUTH-014 |

---

## References

- [PHASE_17_PLANNING.md](../build/PHASE_17_PLANNING.md)
- [ACCESS_CONTROL_MATRIX.md](../security/ACCESS_CONTROL_MATRIX.md)
- [REG_V2_GOLDEN_BASELINE_PLAN.md](REG_V2_GOLDEN_BASELINE_PLAN.md)
