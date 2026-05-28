# Access Control Matrix (Phase 17 — Planning)

## Status

Planning only. Describes intended behaviour after Phase 17 implementation. Current runtime: **no authentication**.

## Roles

| Role ID | Description |
|---------|-------------|
| `developer_admin` | Engineering; full internal access; future admin/config tools |
| `internal_researcher` | Scientists/product R&D; create runs; view artefacts and evidence |
| `compliance_reviewer` | Regulatory/compliance review; export-guarded artefacts; read-heavy |
| `read_only_viewer` | Stakeholder read access; no run creation |

**Hierarchy (for “minimum role” checks):** `read_only_viewer` < `compliance_reviewer` < `internal_researcher` < `developer_admin` (implementation may use explicit sets per route).

---

## Role × capability matrix

| Capability | developer_admin | internal_researcher | compliance_reviewer | read_only_viewer |
|------------|:---------------:|:-------------------:|:-------------------:|:----------------:|
| Start Phase 1 run (`POST /api/runs`) | ✅ | ✅ | ❌ | ❌ |
| Start Phase 2 run (`POST /api/runs/phase2`) | ✅ | ✅ | ❌ | ❌ |
| View ranked ingredients | ✅ | ✅ | ✅ | ✅ |
| View formulas | ✅ | ✅ | ✅ | ✅ |
| View dossiers (list + detail) | ✅ | ✅ | ✅ | ✅ |
| View report | ✅ | ✅ | ✅ | ✅ |
| View agent outputs | ✅ | ✅ | ✅ | ✅ |
| View scientific evidence (via agents / UI) | ✅ | ✅ | ✅ | ✅ |
| `GET /api/evidence/preview` | ✅ | ✅ | ✅ | ❌ |
| `GET .../evidence-v2-preview` (flag on) | ✅ | ✅ | ✅ | ❌ |
| Export-guarded report/dossier/formula (flag on) | ✅ | ✅ | ✅ | ✅ (read) |
| Access config/status (future) | ✅ | ❌ | ❌ | ❌ |
| Future admin tools | ✅ | ❌ | ❌ | ❌ |

**Notes:**

- Export guards **block** content (422) based on artefact text, not role — role only grants **permission to attempt** the route when guards are enabled.
- Preview requires `ENABLE_EVIDENCE_V2_PREVIEW=true` **and** role; flag off → **404** (unchanged from Phase 13).

---

## Route protection matrix

Legend:

- **Local dev:** `ENVIRONMENT=local`, `REQUIRE_AUTH=false` → unauthenticated allowed (current behaviour).
- **Staging/prod:** `REQUIRE_AUTH=true` → unauthenticated → **401**; wrong role → **403**.
- **Sensitive:** may contain claim-like text, v2 scores, or retrieval payloads.

| Method | Route | Internal-only | Sensitive | Min role (staging/prod) | Local dev (no auth) | Preview flag | Export guard flag |
|--------|-------|:-------------:|:---------:|-------------------------|---------------------|--------------|-------------------|
| GET | `/api/health` | No | No | *none* (public liveness) | Open | — | — |
| POST | `/api/runs` | No | No | `internal_researcher` | Open | — | — |
| POST | `/api/runs/phase2` | No | No | `internal_researcher` | Open | — | — |
| GET | `/api/runs/{run_id}` | No | Low | `read_only_viewer` | Open | — | — |
| GET | `/api/runs/{run_id}/ranked` | No | Low (scores) | `read_only_viewer` | Open | — | — |
| GET | `/api/runs/{run_id}/formulas` | Yes | Medium (claims) | `read_only_viewer` | Open | — | Enforces when `ENABLE_EXPORT_CLAIM_GUARDS=true` |
| GET | `/api/runs/{run_id}/dossiers` | Yes | Medium | `read_only_viewer` | Open | — | — |
| GET | `/api/runs/{run_id}/dossiers/{ingredient_id}` | Yes | Medium | `read_only_viewer` | Open | — | Enforces when guards on |
| GET | `/api/runs/{run_id}/report` | Yes | **High** | `read_only_viewer` | Open | — | Enforces when guards on |
| GET | `/api/runs/{run_id}/agents/{agent_name}` | Yes | Medium–High | `read_only_viewer` | Open | — | — |
| GET | `/api/runs/{run_id}/evidence-v2-preview` | **Yes** | **High (v2)** | `internal_researcher` | Open if flag on* | **Required** (404 if off) | — |
| GET | `/api/evidence/preview` | Yes | Medium | `internal_researcher` | Open | — | — |
| POST | `/api/runs/{run_id}/pilot-upload` | Yes | Medium | `developer_admin` | Open if `ENABLE_PILOT_UPLOAD` | — | — |

\*Local dev without auth: preview still requires `ENABLE_EVIDENCE_V2_PREVIEW=true`; auth adds role gate in staging/prod.

### Explicitly unguarded by export guards (unchanged Phase 15)

- `GET /api/runs/{run_id}/ranked`
- `GET /api/runs/{run_id}/dossiers` (list)
- `GET /api/runs/{run_id}/evidence-v2-preview`

### Auth + flag combined behaviour (staging/prod)

| Route | No auth | Auth + wrong role | Auth + role + flag off | Auth + role + flag on |
|-------|---------|-------------------|------------------------|----------------------|
| `/evidence-v2-preview` | 401 | 403 | 404 | 200 (preview body) |
| `/report` (guards off) | 401 | 403 | 200 | 200 |
| `/report` (guards on) | 401 | 403 | 200 or 422 | 200 or 422 per guard |

---

## Environment-based restrictions

| Environment | `REQUIRE_AUTH` | `AUTH_MODE` | Preview/guard flags in prod-like |
|-------------|----------------|-------------|----------------------------------|
| `local` | `false` (default) | `disabled` | May enable for dev with caution |
| `staging` | `true` (mandatory) | `internal_token` | Only after auth verified; prefer false initially |
| `production` | `true` (mandatory) | `internal_token` | Default false; enable only with compliance sign-off |

**Fail closed:** `ENVIRONMENT=production` + `REQUIRE_AUTH=false` → application must not start.

---

## Future endpoints (not implemented — plan hooks)

| Route | Min role | Notes |
|-------|----------|-------|
| Admin config/status | `developer_admin` | Phase 17+ future |
| Dedicated export download | `compliance_reviewer` | Not in scope until signed phase |
| Claim generation | `compliance_reviewer` + workflow | Out of scope |

---

## References

- [AUTH_IMPLEMENTATION_PLAN.md](AUTH_IMPLEMENTATION_PLAN.md)
- [PHASE_15_SIGNOFF.md](../build/PHASE_15_SIGNOFF.md) — guarded vs unguarded routes
- [PHASE_13_SIGNOFF.md](../build/PHASE_13_SIGNOFF.md) — preview gating
