# Phase 17 — Internal Authentication & Access Control (Planning Only)

## Status

**Planning complete.** No Phase 17 implementation in this document.

Implementation requires a separate approved phase and sign-off after AUTH-REG tests pass.

## Objective

Produce an **implementation-readiness plan** for internal authentication and access control so the app can be deployed to staging or internal production **without** exposing R&D surfaces to untrusted users — while preserving all scientific invariants (`canonical_v1`, `total_score`, ranking, `/ranked`, shadow v2 preview, default-off export guards).

## Relationship to prior phases

| Phase | Relevance to Phase 17 |
|-------|------------------------|
| 13 | `evidence-v2-preview` is internal, flag-gated, non-ranking |
| 14–15 | Export guards on report/dossier/formulas when `ENABLE_EXPORT_CLAIM_GUARDS=true` |
| 16 | CI, ops docs, deployment blockers — **auth listed as P0 blocker** |

See [PHASE_16_SIGNOFF.md](PHASE_16_SIGNOFF.md), [DEPLOYMENT_BLOCKERS.md](../ops/DEPLOYMENT_BLOCKERS.md), and [INTERNAL_ACCESS_AND_AUTH_PLAN.md](../security/INTERNAL_ACCESS_AND_AUTH_PLAN.md).

## Guardrails (non-negotiable)

Phase 17 planning and future implementation must **not**:

- Change `canonical_v1`, `total_score`, ranking logic, or `/ranked` response shape for authorized users
- Wire `evidence_score_v2` into ranking, persistence, or customer-facing outputs
- Enable `ENABLE_EVIDENCE_V2_PREVIEW` or `ENABLE_EXPORT_CLAIM_GUARDS` by default
- Add migrations, persist v2/guard results, LLM, scraping, pilot loop, vector DB, `canonical_v2`, or `evidence_adjusted_experimental`
- Deploy publicly or imply regulatory approval from guards/preview

Auth is an **access envelope** around existing behaviour, not a scoring feature.

---

## 1. Auth principles

1. **No public deployment without auth** — any host reachable by untrusted users must enforce authentication (401/403).
2. **Local development** may remain unauthenticated only when explicitly configured as local/internal (`ENVIRONMENT=local`, `REQUIRE_AUTH=false`, `AUTH_MODE=disabled`).
3. **Staging and production** must require auth (`REQUIRE_AUTH=true`); startup should **fail closed** if production-like config has auth disabled.
4. **Internal surfaces** (`evidence-v2-preview`, export-guarded artefacts, `/api/evidence/preview`) require authenticated internal roles even when feature flags are on.
5. **Auth must not affect scientific computation** — same orchestrator, scoring engine, and response bodies for authorized callers as today.
6. **Flags remain default-off** — auth does not auto-enable preview or export guards.
7. **Flag enablement + auth** — operational policy: do not enable preview/export guards in any shared environment until auth is active (see Phase 16 policy).

Detail: [AUTH_IMPLEMENTATION_PLAN.md](../security/AUTH_IMPLEMENTATION_PLAN.md).

---

## 2. User roles (proposed)

| Role | Purpose |
|------|---------|
| `developer_admin` | Full internal access; config/status; can enable dev-only diagnostics |
| `internal_researcher` | Run pipelines; view ranked, evidence, artefacts; use preview when flag on |
| `compliance_reviewer` | Read/export review artefacts; export-guard routes when flag on |
| `read_only_viewer` | Read dashboards and ranked/evidence views; **cannot** start runs |

Per-role route access: [ACCESS_CONTROL_MATRIX.md](../security/ACCESS_CONTROL_MATRIX.md).

---

## 3. Route protection matrix

Full matrix (local vs staging/prod, minimum role, sensitivity, flag interaction): [ACCESS_CONTROL_MATRIX.md](../security/ACCESS_CONTROL_MATRIX.md).

Summary:

| Route | Internal-only data | Preview flag | Export guard flag |
|-------|-------------------|--------------|-------------------|
| `POST /api/runs` | No | — | — |
| `POST /api/runs/phase2` | No | — | — |
| `GET /api/runs/{id}/ranked` | Low (scores) | — | — |
| `GET /api/runs/{id}/formulas` | Medium (claims text) | — | Validates when guards on |
| `GET /api/runs/{id}/dossiers` | Medium | — | — |
| `GET /api/runs/{id}/dossiers/{id}` | Medium | — | Validates when guards on |
| `GET /api/runs/{id}/report` | High | — | Validates when guards on |
| `GET /api/runs/{id}/agents/*` | Medium–high | — | — |
| `GET /api/runs/{id}/evidence-v2-preview` | **High (v2 shadow)** | **404 if off** | — |
| `GET /api/evidence/preview` | Medium (retrieval) | — | — |
| `GET /api/health` | None | — | — |

---

## 4. Auth implementation options & recommendation

| Option | Summary | Fit for this codebase |
|--------|---------|------------------------|
| **A — Internal API key / shared token** | `Authorization: Bearer <token>` or `X-Internal-Token`; role map in config | **Recommended for Phase 17 implementation** |
| **B — Session / JWT** | User login, signed JWT, role claims | **Defer to Phase 18+** if multi-user audit per identity is required before external IdP |
| **C — External IdP** | Google / Entra / Auth0 / Clerk | **Defer** until internal deployment is stable and account lifecycle is defined |

### Recommended approach (Phase 17 implementation)

**Start with Option A (internal token + role header or token→role mapping)** because:

- Matches current maturity: single-team internal R&D tool, mock agents, no public users
- Fastest path to unblock **staging/internal** deployment per Phase 16 blockers
- Sufficient to gate preview and export surfaces with role checks
- Minimal frontend change (attach token from env/session storage; no OAuth redirect flow yet)
- Clear upgrade path: token auth can wrap the same dependency layer later used by JWT (Option B)

**Explicit deferrals:**

- Full OAuth/OIDC (Option C) and refresh-token flows → later phase when HR/account provisioning is defined
- Per-user JWT (Option B) → when audit requires non-shared credentials

Rationale detail: [AUTH_IMPLEMENTATION_PLAN.md](../security/AUTH_IMPLEMENTATION_PLAN.md).

---

## 5. Environment flags (planned)

| Flag | Default | Scope |
|------|---------|-------|
| `ENVIRONMENT` | `local` | `local` \| `staging` \| `production` |
| `REQUIRE_AUTH` | `false` | `true` required when `ENVIRONMENT` is staging/production |
| `AUTH_MODE` | `disabled` | `disabled` \| `internal_token` (future: `jwt`) |
| `INTERNAL_API_TOKEN` | unset | Required when `AUTH_MODE=internal_token` and auth required |
| `AUTH_BYPASS_LOCAL_ONLY` | `true` | Only honoured when `ENVIRONMENT=local` and `REQUIRE_AUTH=false` |

**Fail-safe rules (implementation):**

- If `ENVIRONMENT=production` and (`REQUIRE_AUTH=false` or `AUTH_MODE=disabled`) → **refuse startup**
- If `ENABLE_EVIDENCE_V2_PREVIEW=true` or `ENABLE_EXPORT_CLAIM_GUARDS=true` in staging/production without `REQUIRE_AUTH=true` → **refuse startup** (or log fatal and exit)
- Never log `INTERNAL_API_TOKEN` or request bearer values
- CI continues with `REQUIRE_AUTH=false`, `AUTH_MODE=disabled` (unchanged test behaviour)

Reference: [ENVIRONMENT_FLAGS_REFERENCE.md](../ops/ENVIRONMENT_FLAGS_REFERENCE.md) (to be extended at implementation).

---

## 6. Frontend auth plan (planning only)

- **State:** in-memory + `sessionStorage` for internal token (not `localStorage` for long-lived secrets); optional httpOnly cookie if moving to session auth later
- **API client:** attach `Authorization: Bearer <token>` on all `/api/*` calls when `NEXT_PUBLIC_REQUIRE_AUTH=true` (planned flag)
- **Unauthenticated:** show dedicated access-denied view; do not render run/evidence/preview pages
- **Role-aware UI:** hide “Evidence v2 preview” panel unless role + `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW`; hide export-sensitive actions for `read_only_viewer`
- **No tokens in logs, console.debug in production builds, or committed `.env` files**

Detail: [AUTH_IMPLEMENTATION_PLAN.md](../security/AUTH_IMPLEMENTATION_PLAN.md) § Frontend.

---

## 7. Audit logging plan (planning only)

Structured audit events (no content dumps):

| Event | Fields (allowed) |
|-------|------------------|
| `auth.login_success` / `auth.denied` | `user_id` or `role`, `route`, `timestamp`, `client_ip` (optional) |
| `run.created` | `run_id`, `pipeline`, `actor_role`, `timestamp` |
| `evidence_v2_preview.access` | `run_id`, `actor_role`, `timestamp` |
| `export_guard.blocked` | `run_id`, `route`, `violation_codes[]`, `timestamp` — **not** full markdown |
| `artefact.access` | `run_id`, `artefact_type` (report/dossier/formula), `timestamp` |

**Never log:** tokens, passwords, full reports/dossiers, evidence payloads, claim text bodies.

---

## 8. Test plan

AUTH-REG suite defined in [AUTH_ACCESS_TEST_PLAN.md](../testing/AUTH_ACCESS_TEST_PLAN.md) (AUTH-001–AUTH-015).

Must pass alongside existing REG-V2 A/B/C/D/E before Phase 17 sign-off.

---

## 9. Phase 17 implementation boundary

### Allowed in future Phase 17 implementation

- Auth planning docs (this phase)
- Config flags + validation (fail-closed in production-like env)
- Internal-token middleware / FastAPI dependencies
- Route-level role guards
- AUTH-REG tests
- Frontend access-denied and conditional UI
- Audit log hooks (structured, redacted)
- `.env.example` entries (placeholders only)
- CI job matrix slice with `REQUIRE_AUTH=true` (optional)

### Not allowed in future Phase 17 implementation

- Scoring/ranking/`/ranked` shape changes
- v2 in ranking or persistence; customer-facing v2
- Default-on preview or export guards
- Public deployment
- LLM, scraping, pilot loop, vector DB, `canonical_v2`, claim generation
- OAuth/IdP unless explicitly approved in a later phase plan

---

## 10. Sign-off criteria (implementation phase)

Before **Phase 17 implementation** sign-off:

- [ ] Backend tests pass (existing + AUTH-REG)
- [ ] Frontend tests pass
- [ ] REG-V2 A/B/C/D/E pass
- [ ] Unauthorized requests blocked when `REQUIRE_AUTH=true`
- [ ] Authorized responses match pre-auth shapes (ranked, scores, agents)
- [ ] No scoring/ranking changes (AUTH-008, AUTH-009)
- [ ] `/ranked` unchanged for authorized users (AUTH-010)
- [ ] No secrets in logs (AUTH-011)
- [ ] Production-like config fails closed without auth (AUTH-012, AUTH-013)
- [ ] Preview/export require role + flags (AUTH-006, AUTH-007, AUTH-014)
- [ ] Consistent 401/403 bodies (AUTH-015)

---

## Deliverables (Phase 17 planning)

| Document | Path |
|----------|------|
| This plan | `docs/build/PHASE_17_PLANNING.md` |
| Auth implementation plan | `docs/security/AUTH_IMPLEMENTATION_PLAN.md` |
| Access control matrix | `docs/security/ACCESS_CONTROL_MATRIX.md` |
| AUTH test plan | `docs/testing/AUTH_ACCESS_TEST_PLAN.md` |

---

## Planning verdict

**PHASE 17 PLANNING PASS** — safe to implement Phase 17 under the documented boundary, starting with internal token auth (Option A) and deferring OAuth/JWT to a later phase.

### Notes

- Actual route list includes `GET /api/runs/{id}` and conditional `POST .../pilot-upload`; matrix covers these.
- Network allowlisting (VPN/private subnet) remains recommended defense-in-depth alongside auth.
- GitHub Actions auth matrix is optional until implementation lands.

### Next step

**Phase 17 implementation** (separate task): add flags, middleware, tests, minimal frontend gate — no scoring changes.
