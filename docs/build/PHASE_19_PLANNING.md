# Phase 19 — Real Retrieval MVP (Planning Only)

## Status

**Planning complete.** Implementation **not started.**

Sign-off target after implementation: `docs/build/PHASE_19_SIGNOFF.md` (to be created).

## Objective

Turn **existing** PubMed / ClinicalTrials.gov retrieval infrastructure into the **default internal evidence path** for screening — without changing ranking, `total_score`, or `/ranked`.

This advances the product from **Internal Local MVP** toward **Internal Evidence MVP** (see [FUNCTIONAL_APP_DEFINITION_OF_DONE.md](../product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md)).

## What Phase 19 is not

- Not greenfield retrieval (adapters and `EvidenceRetrievalService` exist since Phase 4–5)
- Not LLM summarisation (Phase 20)
- Not ranking or scoring changes
- Not customer-facing claims or deployment

## Product capability improved

| Area | Today | After Phase 19 (planned) |
|------|--------|---------------------------|
| Scientific Evidence Agent | Uses `EvidenceRetrievalService` when pipeline runs; default env is `mock` | Same code path; **documented internal profile** + clearer UI for `live_optional` runs |
| Evidence dashboard | Shows `retrieval_mode`, sources, MOCK badges | **Live vs mock**, registry/metadata warnings, partial-failure states |
| Developer preview | `GET /api/evidence/preview` respects `RETRIEVAL_MODE` | Same; aligned labelling with run evidence |
| Ranking | `canonical_v1` heuristic | **Unchanged** |

Phase 19 improves **internal evidence visibility and trustworthiness of labelling**, not commercial decision quality.

## Finish line alignment

| Finish line | Phase 19 contribution |
|-------------|------------------------|
| Internal Local MVP | Already met (Phase 18) |
| **Internal Evidence MVP** | **Partial** — real retrieval usable on demand; full Evidence MVP may still need LLM narrative (Phase 20) |
| Production Product | No change |

## Recommended approach (summary)

### Retrieval strategy

- **Default remains `mock`** in `.env.example`, CI, and golden tests.
- **`live_optional`** is the only live mode — explicit env change + documented internal runbook.
- **No new mode** in Phase 19 unless required for clarity (e.g. alias forbidden).

### Evidence Agent

**Recommend Option A** — pipeline uses existing `EvidenceRetrievalService` when `RETRIEVAL_MODE=live_optional` (already implemented in `ScientificEvidenceAgent`).

- **Reject Option B** (preview-only live) as primary — duplicates persisted run evidence.
- **Defer Option C** (per-run retrieval mode) — env-level is sufficient for MVP; per-run can be Phase 19+ or 20 if needed.

### Persistence

**Persist live sources inside Scientific Evidence Agent output** (existing `agent_outputs.output_json`) — no new tables in Phase 19.

### UI

Enhance Evidence page and related components to surface retrieval outcome, source provenance, and “not proof / not ranking” copy.

## Documentation deliverables (this phase)

| Document | Purpose |
|----------|---------|
| [PHASE_19_PLANNING.md](PHASE_19_PLANNING.md) | This file — scope and verdict |
| [REAL_RETRIEVAL_MVP_PLAN.md](../design/REAL_RETRIEVAL_MVP_PLAN.md) | Technical implementation plan |
| [REAL_RETRIEVAL_TEST_PLAN.md](../testing/REAL_RETRIEVAL_TEST_PLAN.md) | RET-001–RET-015 test plan |

## Implementation boundary (future)

### Allowed

- UI labels, banners, and table columns for live/mock/registry/metadata
- Small, non-scoring metadata on evidence API responses (if needed for UI only)
- Docs: internal run profile, env examples, operator checklist
- Tests: RET suite + REG-V2 re-run
- Optional: persist `retrieval_mode` used at run start on run record (audit) — **no migration required** if read from evidence agent output only

### Not allowed

See [REAL_RETRIEVAL_MVP_PLAN.md](../design/REAL_RETRIEVAL_MVP_PLAN.md) § Not allowed.

## Exit criteria (for future sign-off)

- Backend + frontend tests pass
- Default `mock` unchanged
- `live_optional` explicit and documented
- Live sources labelled; failures safe (no invented evidence)
- REG-V2 golden: `total_score`, rank order, `/ranked` unchanged
- No LLM, scraping, ranking, or v2 customer-facing changes

## Planning verdict

**PHASE 19 PLANNING PASS** — safe to implement Real Retrieval MVP as **productization + labelling + tests** on existing retrieval stack, not a rewrite.

### Notes

1. **Most backend wiring already exists** — Phase 19 implementation effort is weighted toward UI, docs, and regression tests.
2. **Run summary `config`** today reflects *current* settings, not historical — evidence agent output already stores `retrieval_mode` at run time; UI should prefer that for completed runs.
3. **Internal Evidence MVP** may still require Phase 20 (LLM) for dossier/report quality even after Phase 19.

## Next step

**Phase 19 implementation** (separate approved task): follow [REAL_RETRIEVAL_MVP_PLAN.md](../design/REAL_RETRIEVAL_MVP_PLAN.md) and [REAL_RETRIEVAL_TEST_PLAN.md](../testing/REAL_RETRIEVAL_TEST_PLAN.md).
