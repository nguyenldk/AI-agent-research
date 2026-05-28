# Phase 8 Option B Sign-Off

## Objective

Design a **safe, auditable, optional** future path for evidence-informed scoring using Phase 5–6 artifacts (`evidence_sources`, `grounded_observations`, `evidence_quality_assessments`) **without** changing production behaviour, `canonical_v1`, `total_score`, ranking order, or application code.

This phase is **planning documentation only** — not implementation.

References:

- [PHASE_8_OPTION_B.md](PHASE_8_OPTION_B.md) — phase summary and scope
- [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) — full technical design

## Planning documentation summary

| Deliverable | Purpose |
|-------------|---------|
| [PHASE_8_OPTION_B.md](PHASE_8_OPTION_B.md) | Phase scope, design principles, version identifiers, implementation gate |
| [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) | Draft `evidence_score_v2` formula, scoring bands, safety rules SR-01–SR-10, shadow/experimental comparison strategy, required future tests |

Key design decisions documented (not implemented):

- Five-factor evidence dimension: source quality, fasting-drink relevance, uncertainty, claim safety, mock/demo penalty
- Future version tags: `evidence_v2_preview` (shadow), `evidence_adjusted_experimental`, `canonical_v2_candidate`
- Evidence quality assessments remain **screening aids**, not proof of efficacy
- Metadata/registry records are **not** efficacy proof; mock/demo cannot inflate real evidence scores

## Audit result

**PASS** — Phase 8 Option B planning documentation signed off.

| Severity | Count |
|----------|-------|
| P0 | 0 |
| P1 | 5 (must resolve before any `evidence_score_v2` implementation) |
| P2 | 5 (carried forward) |

## Test results (at sign-off)

| Command | Result |
|---------|--------|
| `alembic upgrade head` | OK |
| `pytest -v` | **75 passed**, 1 deselected |
| `npm run build` | OK |
| `npm run lint` | OK — no ESLint warnings or errors |
| `npm run typecheck` | OK |
| `npm test` | **23/23 passed** |

No application code was modified for Option B; tests confirm the signed-off baseline is unchanged.

## `evidence_score_v2` — not implemented

**`evidence_score_v2` is not implemented.** No backend or frontend scoring logic, runtime environment variables, migrations, or API fields for v2 were added.

Production and mock runs continue to use **`canonical_v1`** for `total_score` and ranking.

## Active scoring baseline

**`canonical_v1` remains the active scoring baseline:**

```text
total_score =
  0.25 × evidence_score +
  0.20 × fasting_relevance_score +
  0.15 × fasting_fit_score +
  0.15 × safety_score +
  0.10 × compliance_score +
  0.10 × formulation_score +
  0.05 × consumer_demand_score
```

Evidence quality assessments are **visible** (Phase 7 dashboard) but **not wired** into scoring.

## Future implementation gate

Any future implementation must be:

| Requirement | Detail |
|-------------|--------|
| **Gated** | Separate phase with sign-off; pass all tests in proposal §9 |
| **Disabled by default** | `EVIDENCE_SCORING_MODE=disabled` in production and CI |
| **Shadow-first** | `evidence_v2_preview` persisted alongside v1; **no** default ranking change |
| **Explicit experimental opt-in** | `total_score_experimental` and optional experimental ranking only with explicit flags |
| **No LLM in scoring** | Deterministic heuristics only, consistent with Phase 6 |

## Critical invariants confirmed

| Invariant | Status |
|-----------|--------|
| `canonical_v1` weights unchanged | Confirmed |
| `total_score` calculation unchanged | Confirmed |
| Ranking order unchanged | Confirmed |
| Evidence quality **not** wired to scoring | Confirmed |
| Backend app code unchanged | Confirmed |
| Frontend app code unchanged | Confirmed |
| No runtime env vars for v2 added | Confirmed |
| No migrations added | Confirmed |
| No real LLM added | Confirmed |
| No scraping added | Confirmed |
| No pilot loop added | Confirmed |

## P1 issues — resolve before future implementation

| ID | Issue | Recommended fix |
|----|-------|-----------------|
| P8B-AUD-001 | Mock-only `S_raw` can be >0 and may mislead users | Mock-only runs: cap ≤14, band-only display; optional null numeric for comparison |
| P8B-AUD-002 | Mock penalty semantics ambiguous | Spec: mock sources only in `A_mock`; never enter non-mock top-k aggregation |
| P8B-AUD-003 | Prohibited claim ingredient-level veto underspecified | Any `prohibited_claim` → ingredient `evidence_score_v2 ≤ 25` + audit flag |
| P8B-AUD-004 | Missing explicit `total_score` equality test when v2 disabled | Add `test_total_score_unchanged_v2_disabled` (byte match with baseline) |
| P8B-AUD-005 | Strong-human band may be reachable from title heuristics alone | Golden fixtures; require ≥2 independent non-mock sources for strong band |

## P2 issues — carried forward

| ID | Issue | Notes |
|----|-------|-------|
| P8B-AUD-006 | README did not reflect Option B planning before this task | Resolved by README update at sign-off |
| P8B-AUD-007 | No `PHASE_8_OPTION_B_SIGNOFF.md` before this task | Resolved by this document |
| P8B-AUD-008 | No automated test for “no customer claims from v2” | Add in implementation phase (export/API guard) |
| P8B-AUD-009 | Universal `formulation_context_missing` flag not fully discussed | Document expected score distribution when implementing v2 |
| P8B-AUD-010 | Observation-level prohibited override remains open | Resolve in workshop (proposal §11 open question 2) |

## Phase 9

**Not started.** No Phase 9 implementation or features were added.

---

*Signed off after audit PASS. Planning documentation only — no scoring implementation.*
