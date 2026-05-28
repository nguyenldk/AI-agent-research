# Phase 12 Sign-Off — Evidence Score V2 Pure Module

## Purpose

Sign off Phase 12: a **disabled-by-default**, **pure**, **deterministic** `evidence_score_v2` calculation module that implements Phase 9–10 safety rules **without** changing production behaviour.

**Boundary statement:** **Module exists; product behaviour unchanged.**

## Scope

| In scope | Out of scope |
|----------|--------------|
| `app/scoring/evidence_v2.py` — `compute_evidence_score_v2()` | Orchestrator / ranking / API / UI wiring |
| `app/schemas/evidence_score_v2.py` | DB persistence or migrations |
| Unit tests + REG-V2 Batch B | Shadow `evidence_v2_preview` fields (Phase 13) |
| `EVIDENCE_V2_MODULE_ENABLED_DEFAULT = False` | Reports, exports, formula, dossiers, claim generation |

## Files created or updated (Phase 12)

| Path | Role |
|------|------|
| `backend/app/scoring/evidence_v2.py` | Pure v2 calculator |
| `backend/app/schemas/evidence_score_v2.py` | Result types |
| `backend/tests/test_evidence_score_v2.py` | Unit tests |
| `backend/tests/test_reg_v2_batch_b.py` | REG-V2-011–022 |
| `docs/build/PHASE_12_EVIDENCE_V2_MODULE.md` | Phase summary |

## REG-V2 Batch B

Implemented in `backend/tests/test_reg_v2_batch_b.py` (REG-V2-011 through REG-V2-022), including mock-only null band, prohibited/unsafe therapeutic caps, registry/metadata strong-band blocks, SH gates, non-mutation of inputs, and confirmation that ranked API has no v2 preview fields.

REG-V2 Batch A (golden `canonical_v1`) remains required and was re-run at sign-off.

## Test baseline (sign-off run)

### Backend

```text
cd backend
alembic upgrade head
pytest -v
→ 108 passed, 1 deselected (integration live retrieval opt-in)
```

### Frontend (unchanged in Phase 12; rechecked)

```text
cd frontend
npm run build   → success
npm run lint    → no ESLint warnings or errors
npm run typecheck → success
npm test        → 23 passed
```

## Exact `evidence_score_v2` status wording

**evidence_score_v2 calculation module exists from Phase 12, but is disabled by default and not wired into ranking, API, UI, database persistence, reports, exports, formula building, dossiers, or claim generation.**

## Explicit invariants (verified)

| Invariant | Status |
|-----------|--------|
| `canonical_v1` active for `total_score` and ranking | ✅ |
| `total_score` formula unchanged | ✅ |
| Ranking order unchanged (REG-V2 Batch A golden) | ✅ |
| Ranked API shape unchanged | ✅ |
| No `evidence_v2_preview` or shadow fields in ranked API | ✅ |
| `evidence_score_v2` disabled by default (`is_evidence_v2_module_enabled()` → `False`) | ✅ |
| v2 not wired into ranking / API / UI / DB / reports / exports / formula / dossiers / claims | ✅ |
| No real LLM in default flow (`AGENT_MODE=mock`) | ✅ |
| No scraping in default flow | ✅ |
| No pilot loop active (`ENABLE_PILOT_UPLOAD=false` default) | ✅ |

## Process recommendation (P1-003)

This workspace may not have git initialized. **Before team-scale work or Phase 13+ implementation:**

1. Initialise git and use branches/PRs.
2. Require CI checks on every merge:
   - **Backend:** `cd backend && alembic upgrade head && pytest -v`
   - **Frontend:** `cd frontend && npm run build && npm run lint && npm run typecheck && npm test`
3. Treat **REG-V2 Batch A** and **Batch B** as mandatory gates before any phase that touches scoring or evidence API fields.

GitHub Actions are optional and were not added in this cleanup (documentation only).

## Known remaining risks before Phase 13

| Risk | Mitigation |
|------|------------|
| Documentation drift (Phase 8–11 “not implemented” vs Phase 12 module) | Addressed in post-audit doc cleanup |
| `MASTER_BUILD_PROMPT.md` broad charter | Warning banner added |
| Ranked UI has lighter disclaimer than Evidence page | Documented; optional UI polish in future maintenance (not Phase 13 v2) |
| `evidence_score_from_grade()` can be misread as bibliometric evidence | Clarified in README and scoring rubric |
| Consumer Insight / Pilot agents in registry but not in active pipeline | Documented in README and agent spec |
| Golden tests depend on full 24-ingredient seed CSV | Documented recapture procedure |
| No git/CI traceability | Process recommendation above |
| `next lint` deprecation warning (Next.js) | Cosmetic; document-only — migrate lint CLI in future frontend maintenance |

## Golden baseline note (P3-003)

Golden fixtures under `backend/tests/fixtures/golden/canonical_v1_ranked/` are **intentional** regression locks. If `docs/data/seed_ingredients.csv` or `canonical_v1` rubric changes intentionally:

```bash
cd backend
python scripts/capture_canonical_v1_golden.py
pytest tests/test_reg_v2_batch_a.py -v
```

Any recapture must be **reviewed and signed off** — it changes the canonical_v1 baseline.

## Known warnings (non-blocking)

| Item | Note |
|------|------|
| Alembic `path_separator` | `backend/alembic.ini` updated with `path_separator = os` to reduce deprecation noise |
| `next lint` deprecated | Cosmetic; no tooling change in this cleanup |

## Final sign-off statement

**Phase 12 is signed off.** The `evidence_score_v2` calculation module exists, is disabled by default, passes REG-V2 Batch B, and does not alter production ranking, API, UI, or persistence. **`canonical_v1` remains the sole active scoring model for product behaviour.**

## Next allowed phase

**Phase 13 — shadow API/UI only** (optional `evidence_v2_preview` for internal screening). **Must not** change `total_score`, rank sort, or `canonical_v1` weights. Requires separate phase doc and sign-off before implementation.

---

*Signed off: post-audit documentation cleanup, May 2026.*
