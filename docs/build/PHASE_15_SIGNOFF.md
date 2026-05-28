# Phase 15 Sign-Off — Runtime Export/Claim Guard Enforcement (Flag-Gated)

## Purpose

Sign off Phase 15: optional **runtime** export/claim guard enforcement wired into selected Phase 2 artefact routes behind a disabled-by-default flag — **without** changing `canonical_v1`, `total_score`, ranking, `/ranked`, evidence v2 preview behaviour, or persistence.

**Boundary statement:** Guards can block export-like artefacts **only when explicitly enabled**; default runtime behaviour remains unchanged.

## Scope

| In scope | Out of scope |
|----------|--------------|
| `ENABLE_EXPORT_CLAIM_GUARDS=false` default + config parsing | Any ranking/scoring changes |
| Runtime validation on `GET /report`, `GET /dossiers/{id}`, `GET /formulas` **only when flag true** | Guarding `/ranked` or changing `/ranked` shape |
| Visible **422** structured errors on block/review-required | Persisting guard results or v2 values |
| Optional success headers on pass (enabled mode) | Customer-facing v2, claim generation, auto-approval |
| REG-V2 Batch E (065–080 required; 081–088 optional) | LLM, scraping, live retrieval, pilot loop, vector DB |

## Files created or updated (Phase 15)

### Created

- `backend/app/services/export_guard_enforcement.py` — enforcement helper (422 mapping + optional pass headers)
- `backend/tests/test_reg_v2_batch_e.py` — REG-V2 Batch E tests
- `docs/build/PHASE_15_IMPLEMENTATION.md` — implementation summary
- `docs/build/PHASE_15_SIGNOFF.md` — this sign-off doc

### Updated

- `backend/app/core/config.py` — `enable_export_claim_guards: bool = False`
- `backend/.env.example` — `ENABLE_EXPORT_CLAIM_GUARDS=false`
- `backend/app/api/routes/phase2.py` — flag-gated enforcement on report/dossier/formulas only
- `backend/pytest.ini` — `export_claim_guard_runtime` marker
- `backend/app/exports/report.py` — “claims to avoid” wording adjusted to avoid embedding prohibited tokens in mock report body
- `backend/app/compliance/export_claim_guard.py` — `missing_australian_disclaimer` severity set to `review` (treated as non-pass in enabled mode)
- `docs/testing/REG_V2_BATCH_E_PLAN.md` — status updated to implemented
- `README.md` — Phase 15 status updated + env + phase table

## Runtime enforcement summary

### Flag default (`ENABLE_EXPORT_CLAIM_GUARDS=false`)

- No guard validation calls required on HTTP request path
- Report / dossier / formula responses remain unchanged (status/body/headers)
- No guard metadata in any response body

### Flag enabled (`ENABLE_EXPORT_CLAIM_GUARDS=true`)

- `GET /api/runs/{run_id}/report` validates returned markdown via `validate_customer_facing_artifact(markdown)`
- `GET /api/runs/{run_id}/dossiers/{ingredient_id}` validates returned markdown via `validate_customer_facing_artifact(markdown)`
- `GET /api/runs/{run_id}/formulas` validates formula claim-like text per formula (claims + rationale)

**Pass:** returns existing response body unchanged; optional headers:

- `X-Export-Guard-Enabled: true`
- `X-Export-Guard-Passed: true`

**Block / review-required:** returns **422** with structured JSON detail (see below). No silent stripping or rewriting.

## Config flag and default

- `ENABLE_EXPORT_CLAIM_GUARDS=false` by default in `backend/.env.example`
- Parsed into `Settings.enable_export_claim_guards` (default `False`)

## Guarded routes (enabled mode only)

- `GET /api/runs/{run_id}/report`
- `GET /api/runs/{run_id}/dossiers/{ingredient_id}`
- `GET /api/runs/{run_id}/formulas`

## Explicitly unguarded routes

- `GET /api/runs/{run_id}/ranked` (**must remain unchanged**)
- `GET /api/runs/{run_id}/dossiers` (list)
- `GET /api/runs/{run_id}/evidence-v2-preview`
- `GET /api/runs/{run_id}/agents/*`
- `POST /api/runs`, `POST /api/runs/phase2`

## Response / error shape (enabled mode only)

### Success (pass)

- Body unchanged
- Optional headers may include: `X-Export-Guard-Enabled`, `X-Export-Guard-Passed`, `X-Customer-Facing-Allowed`

### Failure (blocked or review-required)

HTTP **422** with `detail` containing:

- `message`
- `export_guard_enabled`
- `export_guard_passed`
- `export_guard_blocked`
- `export_guard_review_required`
- `export_guard_violations` (list of `{code,message,severity,matched_text}`)
- `export_guard_warnings` (list)
- `customer_facing_allowed`

**Explicit rule:** do not return `externally_approved: true` (ever).

## REG-V2 Batch E test map

Implemented in `backend/tests/test_reg_v2_batch_e.py`.

### Required (REG-V2-065–080)

- **065** default false
- **066** disabled mode preserves existing responses
- **067** enabled report calls guard validator
- **068** prohibited claim → 422 blocked
- **069** unsafe therapeutic → 422 review/blocked, not approved
- **070** v2 leakage → 422 blocked
- **071** mock-as-proof → 422 blocked
- **072** registry-as-proof → 422 blocked
- **073** `/ranked` unchanged; no guard metadata
- **074** `canonical_v1` totals unchanged with guards enabled
- **075** ranking order unchanged with guards enabled
- **076** 422 failures do not mutate persisted artefacts
- **077** preview endpoint unaffected by export guard flag
- **078** no LLM/retrieval/scraping/pilot/external API usage in enforcement
- **079** missing AU disclaimer → 422 review/block
- **080** deterministic fixtures

### Optional (REG-V2-081–088)

Backward compat checks, pass headers, additional route coverage, and “safe mock report passes when enabled”.

## Test results (audit run)

### Backend

```text
cd backend
alembic upgrade head
pytest -v
→ 176 passed, 1 skipped, 1 deselected
```

### Frontend (no Phase 15 runtime changes)

```text
cd frontend
npm run build
npm run lint
npm run typecheck
npm test
→ 27 passed
```

## Explicit invariants (verified)

- `canonical_v1` active ✅
- `total_score` unchanged ✅
- ranking unchanged ✅
- `/ranked` unchanged (no guard/v2 metadata) ✅
- disabled mode preserves existing responses ✅
- preview endpoint unaffected ✅
- `evidence_score_v2` remains non-ranking, non-customer-facing ✅
- v2 not persisted ✅
- guard results not persisted ✅
- no LLM ✅
- no scraping ✅
- no live retrieval ✅
- no pilot loop ✅
- no vector DB ✅

## Notes (non-blocking)

- The Phase 2 report “claims to avoid” section was changed to avoid embedding prohibited tokens in the report body (prevents false-positive blocks when guards are enabled). This is copy-only and does not affect scoring or ranking.
- `missing_australian_disclaimer` is `review` severity and is treated as non-pass when guard enforcement is enabled.
- 422 is used for both **blocked** and **review-required** outcomes to avoid any implied external approval.
- One skipped Batch D preview test remains (documented by pytest output); preview behaviour is still covered by enabled/disabled fixtures.

## Remaining risks before Phase 16

- No auth / internal-only protection for export-like routes when guards are enabled (deployment concern; not a Phase 15 requirement).
- Pattern list maintenance for prohibited/unsafe paraphrases requires periodic review.
- If future dedicated download routes are added, they must reuse the same enforcement helper and preserve default-off behaviour.

## Final sign-off statement

Phase 15 is signed off as **within boundary**: export/claim guard enforcement is **disabled by default**, **visible on failure**, **non-mutating**, and does not change ranking/scoring or evidence v2 preview behaviour.

## Next allowed phase

**Phase 16 planning only** — production hardening (auth assumptions, CI gates, deployment readiness) without any `canonical_v2` / experimental totals / ranking changes unless separately approved.

