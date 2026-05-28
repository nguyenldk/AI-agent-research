# Authentication Implementation Plan (Phase 17 — Planning)

## Status

Planning only. Supersedes the high-level sketch in [INTERNAL_ACCESS_AND_AUTH_PLAN.md](INTERNAL_ACCESS_AND_AUTH_PLAN.md) for implementation detail. No runtime auth exists yet.

## Purpose

Define how to protect the fasting-drink research API and dashboard before any **non-local** deployment, without altering scientific outputs.

---

## 1. Auth principles (implementation targets)

| Principle | Implementation expectation |
|-----------|---------------------------|
| No public deployment without auth | Reverse proxy + `REQUIRE_AUTH=true` on staging/production |
| Local may be open | `ENVIRONMENT=local`, `REQUIRE_AUTH=false`, `AUTH_MODE=disabled` |
| Staging/production require auth | Startup validation; 401 without credentials |
| Protect preview & export surfaces | Role check **in addition to** existing feature flags |
| Auth ≠ scoring | Middleware/dependencies run **before** route handlers; handlers unchanged |
| Flags stay default-off | Auth module does not set preview/guard env vars |

---

## 2. Recommended approach: Option A first (internal token)

### Phase 17 implementation (recommended)

**Mode:** `AUTH_MODE=internal_token`

**Mechanism:**

1. Client sends `Authorization: Bearer <INTERNAL_API_TOKEN>` (or dedicated header `X-Internal-Token` — pick one at implementation; prefer standard Bearer).
2. Backend validates token against configured secret(s) from environment (never committed).
3. Role resolved by:
   - **v1 (simplest):** single token → fixed role (e.g. all holders are `internal_researcher`), **or**
   - **v1.1 (preferred):** map of `token_hash → role` in config/secret store for four roles without JWT yet.

**Why not JWT/OAuth in Phase 17:**

- No user directory or HR integration exists
- REG-V2 and product tests assume stable mock pipelines — minimize moving parts
- Deployment blocker is “anyone on the internet can hit preview/report” — token stops that quickly

### Phase 18+ (optional, not Phase 17)

| Option | When |
|--------|------|
| **B — JWT/session** | Multiple named users, session expiry, refresh tokens |
| **C — External IdP** | Enterprise SSO, account lifecycle, MFA |

JWT layer should reuse the same `require_role()` dependencies introduced in Phase 17.

---

## 3. Auth option comparison

### Option A — Internal API key / shared token

| Pros | Cons |
|------|------|
| Simple, fast, testable | Weak per-user accountability if one shared token |
| Works with curl/CI | Rotation requires ops discipline |
| No third-party dependency | Not suitable for large teams without token→role map |

### Option B — Session / JWT

| Pros | Cons |
|------|------|
| Per-user identity, audit trail | Login UI, secret signing keys, expiry handling |
| Fine-grained roles in claims | More code + tests |

### Option C — External IdP (Google, Entra, Auth0, Clerk, Firebase)

| Pros | Cons |
|------|------|
| Production-grade lifecycle | Config, redirect URIs, tenant setup |
| MFA, offboarding | Overkill for solo/local R&D |

**Decision:** Implement **Option A** in Phase 17; document extension points for B/C.

---

## 4. Backend architecture (planned)

### 4.1 Configuration (`app/core/config.py` — future)

```text
environment: Literal["local", "staging", "production"] = "local"
require_auth: bool = False
auth_mode: Literal["disabled", "internal_token"] = "disabled"
internal_api_token: str | None = None          # single-token mode
# optional: internal_api_tokens_json: str | None  # {"token":"role",...} from secret manager
auth_bypass_local_only: bool = True             # only if environment==local and not require_auth
```

**Startup validation (fail closed):**

- `environment in (staging, production)` → `require_auth` must be `True`, `auth_mode` must not be `disabled`
- `auth_mode == internal_token` and `require_auth` → token must be set (min length enforced)
- If preview or export guards enabled in staging/production → `require_auth` must be `True`
- Log `auth_mode` and `require_auth` at startup — **never** log token value

### 4.2 Middleware / dependencies

- `get_current_principal()` → `Principal(role: Role, subject: str)` or raises 401
- `require_roles(*roles)` → raises 403 if role not in set
- Apply globally via router dependencies or `APIRouter(dependencies=[...])` per tag:
  - `runs`, `phase2`, `evidence`, `evidence_v2_preview`
- **Exclude** `GET /api/health` from auth (liveness only; no data)

### 4.3 Interaction with feature flags

| Surface | Auth check | Flag check |
|---------|------------|------------|
| `evidence-v2-preview` | `internal_researcher`+ (or `developer_admin`) | `ENABLE_EVIDENCE_V2_PREVIEW` → else 404 |
| Report/dossier/formulas with guards | `compliance_reviewer` or `internal_researcher`+ | `ENABLE_EXPORT_CLAIM_GUARDS` → else pass-through |
| `/api/evidence/preview` | `internal_researcher`+ | `RETRIEVAL_MODE` unchanged |

Auth runs **first**; existing flag logic unchanged inside handlers.

### 4.4 Error responses

**401 Unauthorized** — missing/invalid token:

```json
{
  "detail": "Authentication required.",
  "code": "auth_required"
}
```

**403 Forbidden** — valid auth, insufficient role:

```json
{
  "detail": "Insufficient permissions for this resource.",
  "code": "forbidden",
  "required_roles": ["compliance_reviewer"]
}
```

Do not leak whether a run_id exists on 403 vs 404 for sensitive routes (optional hardening: return 404 for cross-tenant — N/A until multi-tenant).

---

## 5. Environment flags

See [ACCESS_CONTROL_MATRIX.md](ACCESS_CONTROL_MATRIX.md) and [PHASE_17_PLANNING.md](../build/PHASE_17_PLANNING.md).

| Flag | Local default | Staging/prod |
|------|---------------|--------------|
| `ENVIRONMENT` | `local` | `staging` / `production` |
| `REQUIRE_AUTH` | `false` | `true` (enforced at startup) |
| `AUTH_MODE` | `disabled` | `internal_token` |
| `INTERNAL_API_TOKEN` | unset | from secret manager |
| `AUTH_BYPASS_LOCAL_ONLY` | `true` | ignored |

**CI:** keep `REQUIRE_AUTH=false` so REG-V2/AUTH suites control auth explicitly in test fixtures.

---

## 6. Frontend auth plan (planning only)

### 6.1 Configuration

| Planned flag | Default | Purpose |
|--------------|---------|---------|
| `NEXT_PUBLIC_REQUIRE_AUTH` | `false` | Gate login screen |
| `NEXT_PUBLIC_AUTH_MODE` | `disabled` | Match backend mode |
| Existing `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | `false` | Unchanged |

Token for local internal testing: developer sets in `.env.local` (gitignored), not `NEXT_PUBLIC_*` if avoidable — prefer **server-side BFF proxy** in a later hardening pass. For Phase 17 minimum: `NEXT_PUBLIC_INTERNAL_API_TOKEN` only acceptable for **local** builds with README warning; staging should use login form posting to backend session (defer) or manual Bearer in dev tools.

**Pragmatic Phase 17 frontend:** internal dashboard prompts for token once per session → stored in `sessionStorage` → `api.ts` attaches header.

### 6.2 API client (`frontend/lib/api.ts` — future)

- `getAuthHeaders(): Record<string, string>` reads session token
- On 401: clear session, redirect to `/access-denied` or `/login`
- On 403: show role-specific message; do not retry with stripped auth

### 6.3 UI gating

| UI area | Rule |
|---------|------|
| New run buttons | Hide for `read_only_viewer` |
| Evidence v2 panel | Requires preview flag **and** role |
| Report/dossier links | Show for researchers; compliance for guard review workflows |
| Ranked table | Unchanged columns — no v2 column |

### 6.4 Security hygiene

- No token in `console.log`, Sentry breadcrumbs, or analytics
- No token in URL query params
- `.env.example` uses placeholders only

---

## 7. Audit logging plan

**Logger name:** `audit.auth`, `audit.access` (structured JSON lines).

| Event type | When | Logged fields |
|------------|------|---------------|
| `auth.success` | Valid token | `subject`, `role`, `route`, `timestamp` |
| `auth.denied` | Missing/invalid token | `route`, `reason`, `timestamp` |
| `auth.forbidden` | Wrong role | `role`, `route`, `required_roles`, `timestamp` |
| `run.created` | POST runs/phase2 | `run_id`, `pipeline`, `role`, `timestamp` |
| `preview.accessed` | evidence-v2-preview 200 | `run_id`, `role`, `timestamp` |
| `export_guard.blocked` | 422 from guard | `run_id`, `route`, `violation_codes`, `timestamp` |
| `artefact.read` | report/dossier/formula 200 | `run_id`, `artefact`, `role`, `timestamp` |

**Prohibited in audit logs:** bearer tokens, `INTERNAL_API_TOKEN`, full markdown, evidence JSON, PII beyond internal user ids.

---

## 8. Local development mode

| Setting | Behaviour |
|---------|-----------|
| `ENVIRONMENT=local`, `REQUIRE_AUTH=false` | Current behaviour preserved (AUTH-001) |
| `ENVIRONMENT=local`, `REQUIRE_AUTH=true` | Test auth locally before staging |
| `AUTH_BYPASS_LOCAL_ONLY=true` | Only applies when `ENVIRONMENT=local` and `REQUIRE_AUTH=false` |

Developers testing preview/guards locally should use auth-on + token to mirror staging.

---

## 9. Staging / production requirements

Before internal staging URL goes live:

1. `REQUIRE_AUTH=true`, `AUTH_MODE=internal_token`, token from secret manager
2. CORS allowlist = internal frontend origin only
3. Preview and export guard flags remain **false** until auth verified in staging
4. TLS termination at reverse proxy
5. Network restriction (VPN / private subnet) recommended
6. Run AUTH-REG + full REG-V2 + manual full-regression workflow (Phase 16)
7. Release checklist updated with auth verification steps

---

## 10. Implementation checklist (future — not started)

- [ ] Extend `Settings` + `.env.example`
- [ ] `app/auth/principal.py`, `app/auth/dependencies.py`
- [ ] Startup validation in `main.py` lifespan (fail closed)
- [ ] Wire dependencies on routers (not on scoring modules)
- [ ] AUTH-REG test module
- [ ] Frontend access-denied page + api header helper
- [ ] Extend `ENVIRONMENT_FLAGS_REFERENCE.md`
- [ ] Update `DEPLOYMENT_BLOCKERS.md` when auth ships

---

## References

- [ACCESS_CONTROL_MATRIX.md](ACCESS_CONTROL_MATRIX.md)
- [AUTH_ACCESS_TEST_PLAN.md](../testing/AUTH_ACCESS_TEST_PLAN.md)
- [PHASE_17_PLANNING.md](../build/PHASE_17_PLANNING.md)
- [DEPLOYMENT_BLOCKERS.md](../ops/DEPLOYMENT_BLOCKERS.md)
