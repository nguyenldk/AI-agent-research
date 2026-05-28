# Phase 15 — Runtime Export/Claim Guard Enforcement (Planning Only)

## Status

**Planning completed · Implementation not started**

| Item | Status |
|------|--------|
| Phase 15 objective | Plan optional **runtime** wiring of Phase 14 `export_claim_guard` into export-like HTTP routes |
| Phase 14 guard library | **Signed off** — `validate_customer_facing_artifact()` + REG-V2 Batch D |
| Runtime enforcement | **Not active** — no `ENABLE_EXPORT_CLAIM_GUARDS` in config yet |
| `canonical_v1` / ranking | **Unchanged** — must remain unchanged in Phase 15 implementation |
| REG-V2 Batch E | **Planned** — not implemented |

## Objective

Define **implementation-readiness** for opt-in runtime export/claim guard enforcement behind:

```text
ENABLE_EXPORT_CLAIM_GUARDS=false   # default
```

When disabled, all existing HTTP responses for report, dossier, formula, and ranked routes remain **byte-for-byte compatible** (status, body, headers).

When enabled, **selected export-like routes** validate outbound artefacts using the Phase 14 pure guard module. Guard failures must be **visible** (structured 422), never silently dropped. Guards must **not** alter scoring, ranking, `/ranked`, v2 preview, or persisted artefacts.

Phase 15 is **not** about changing rankings, making v2 customer-facing, auto-approving claims, or adding claim-generation agents.

## Deliverables (this phase)

| Document | Purpose |
|----------|---------|
| [PHASE_15_PLANNING.md](PHASE_15_PLANNING.md) | This file — scope, decisions, sign-off criteria |
| [EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md](../design/EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md) | Route matrix, config, response/error shapes, frontend planning |
| [REG_V2_BATCH_E_PLAN.md](../testing/REG_V2_BATCH_E_PLAN.md) | Future tests REG-V2-065–080+ |

## Relationship to prior phases

| Phase | Relevance |
|-------|-----------|
| Phase 13 | `evidence-v2-preview` remains gated; **unaffected** by export guard flag |
| Phase 14 | Guard **library** + Batch D; Phase 15 wires **routes only** when flag enabled |
| Phase 11–12 | Golden `canonical_v1` + v2 module — must stay green |
| Future Phase 16+ | Dedicated `/export/download`, PDF/CSV, claim-generation — reuse same enforcement helper |

## Planning decision: runtime enforcement option

| Option | Summary | Phase 15 recommendation |
|--------|---------|-------------------------|
| **A** | Guard metadata only; no blocking | **Reject** — does not meet enforcement objective |
| **B** | Block only future explicit download/export routes | **Defer partial** — no such routes exist today |
| **C (scoped)** | Block **export-like** report / dossier body / formulas when flag enabled | **Recommend** — minimal surface, uses existing artefacts |

**Chosen approach: Option C (scoped).**

Rationale:

1. Phase 14 already classifies `GET .../report`, `GET .../dossiers/{id}`, and `GET .../formulas` as full customer-facing-risk artefacts.
2. Option B alone would leave **zero** runtime protection until a new download route ships.
3. Option A would not satisfy “guard failures must be visible” as enforcement.
4. Scoping excludes `/ranked`, dossier **list**, agent JSON, and preview — preserving dashboard behaviour and golden tests.
5. Default flag `false` preserves today’s HTTP contract for all environments until explicitly opted in.

Future dedicated download routes (Option B) should call the **same** `enforce_export_guard_for_response()` helper added in Phase 15 implementation.

## Routes selected for future guarding (flag enabled)

| Route | Guard in Phase 15? |
|-------|-------------------|
| `GET /api/runs/{id}/report` | **Yes** — full markdown body |
| `GET /api/runs/{id}/dossiers/{ingredient_id}` | **Yes** — full markdown body |
| `GET /api/runs/{id}/formulas` | **Yes** — JSON including `suggested_claims` |
| `GET /api/runs/{id}/dossiers` | **No** — preview snippets only |
| `GET /api/runs/{id}/ranked` | **No** |
| `GET /api/runs/{id}/evidence-v2-preview` | **No** |
| `GET /api/runs/{id}/agents/*` | **No** |
| Future export/download | **Yes** (same helper) — not implemented in Phase 15 |

Detail: [EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md](../design/EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md).

## Config plan

| Variable | Default | Layer |
|----------|---------|-------|
| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` | Backend `Settings.enable_export_claim_guards` |
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | Independent — preview unaffected |
| `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | `false` | Independent |

Add to `backend/.env.example` with comment: internal/staging only until sign-off.

**CI recommendation:** run Batch E tests with `ENABLE_EXPORT_CLAIM_GUARDS=true` in a dedicated job; default developer `.env` stays `false`.

## Implementation boundary (future — Phase 15 implementation)

### Allowed

- `enable_export_claim_guards` in `app/core/config.py` (default `false`)
- Thin enforcement helper in `app/services/export_guard_enforcement.py` (or equivalent)
- Guard calls in `phase2.py` report / dossier / formula handlers **only when flag true**
- Optional response headers on pass (no body change for markdown)
- Structured **422** on block/review-required for guarded routes
- `backend/tests/test_reg_v2_batch_e.py` — REG-V2-065–080+
- `pytest.ini` marker `export_claim_guard_runtime` (optional)
- Docs: `PHASE_15_IMPLEMENTATION.md`, `PHASE_15_SIGNOFF.md` (after impl)
- Frontend **planning-only** copy doc section (no runtime UI required for sign-off)

### Not allowed

- Change `canonical_v1`, `total_score`, ranking logic, or `/ranked` response shape
- Add `evidence_score_v2` to customer-facing outputs
- Persist guard results or v2 to DB (unless separately approved)
- Auto-approve claims; `externally_approved` remains always `false`
- Claim-generation endpoints or agents
- LLM, scraping, pilot loop, live retrieval, pgvector
- `canonical_v2`, `evidence_adjusted_experimental`
- Weaken Phase 13 preview gating
- Silent content stripping without audit trail

## Sign-off criteria (before Phase 15 implementation sign-off)

| Gate | Requirement |
|------|-------------|
| REG-V2 Batch A | Green |
| REG-V2 Batch B | Green |
| REG-V2 Batch C | Green |
| REG-V2 Batch D | Green |
| REG-V2 Batch E | Green (065–080 required) |
| Disabled mode | Report/dossier/formula responses **unchanged** vs pre-Phase-15 baseline |
| Enabled mode | Blocked/review exports return visible 422; no silent drops |
| `/ranked` | Unchanged with guards on or off |
| `canonical_v1` | Golden totals unchanged with guards enabled |
| Ranking order | Unchanged with guards enabled |
| Preview endpoint | Unchanged with guards enabled |
| No new external deps | No LLM/retrieval/scraping/pilot/vector in guard path |

## Files to create in Phase 15 implementation (planned)

| Path | Role |
|------|------|
| `backend/app/services/export_guard_enforcement.py` | Map `GuardResult` → HTTP 422 / pass headers |
| `backend/app/core/config.py` | `enable_export_claim_guards` |
| `backend/app/api/routes/phase2.py` | Conditional guard hooks |
| `backend/tests/test_reg_v2_batch_e.py` | Batch E |
| `backend/.env.example` | Flag documentation |
| `docs/build/PHASE_15_IMPLEMENTATION.md` | Post-impl summary |

**No Alembic migrations** planned.

## Remaining risks before implementation

| Risk | Mitigation |
|------|------------|
| Operators enable guards in dev and confuse 422 with “broken API” | Document flag; MOCK badges; README |
| Markdown routes change from 200-only to occasional 422 | Flag default false; Batch E disabled-mode regression |
| Formulas JSON shape change if guard metadata embedded in body | Prefer **headers-only** on pass; 422 body only on failure |
| Guard false positive on mock report boilerplate | Reuse Batch D fixtures; golden mock reports must pass |
| No auth on API | Treat guarded routes as internal; auth deferred to deployment phase |

## Next step after planning

1. Review and approve this plan + runtime enforcement design + Batch E map.
2. Implement Phase 15 under boundary (config + route hooks + Batch E only).
3. Re-run full pytest + frontend tests.
4. Publish `PHASE_15_SIGNOFF.md` — **not** in this planning task.

---

*Planning only — no runtime, scoring, API, UI, or database behaviour changed.*
