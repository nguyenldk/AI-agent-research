# Phase 9 — P1 Design Resolution (Planning Only)

## Status

**Planning completed · Not implemented · Not signed off for implementation**

| Item | Status |
|------|--------|
| Phase 9 objective | Resolve Phase 8 Option B **P1** design issues before any v2 code |
| Implementation | **Not started** |
| `evidence_score_v2` | **Not implemented** *(at Phase 9 close — historical)* |
| `canonical_v1` | **Active** (unchanged) |

> **Clarification (post–Phase 12):** At Phase 9, `evidence_score_v2` was design-only. As of Phase 12, a **pure calculation module** exists (`app/scoring/evidence_v2.py`) but is **disabled by default** and **not wired** into product behaviour. This document remains accurate as **Phase 9 planning history**.
| `total_score` | **Unchanged** |
| Ranking | **Unchanged** |
| Evidence quality → scoring | **Not wired** |
| Backend / frontend code | **Unchanged** |
| Migrations | **None** |
| Runtime env vars for v2 | **None** |
| Real LLM / scraping / pilot loop | **Not added** |

## Objective

Close all **P1** audit findings (P8B-AUD-001 through P8B-AUD-005) from [PHASE_8_OPTION_B_SIGNOFF.md](PHASE_8_OPTION_B_SIGNOFF.md) with normative design decisions so a future implementation phase can proceed without ambiguity.

**This phase produces documentation only.** No scoring implementation, no API changes, no dashboard changes.

## Deliverables

| Document | Purpose |
|----------|---------|
| [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) | Authoritative P1 resolutions, gates, tests, UI requirements |
| [PHASE_9_PLANNING.md](PHASE_9_PLANNING.md) | This file — phase summary and sign-off checklist |
| [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) | Updated cross-links only (parent design unchanged in substance) |
| [README.md](../../README.md) | Phase 9 planning status (minimal) |

## P1 resolution summary

| ID | Issue | Resolution (safest) |
|----|-------|---------------------|
| **P8B-AUD-001** | Mock-only `S_raw` > 0 misleads | Ingredient `evidence_score_v2 = **null**`; band `mock_demo_not_scored`; UI **“Mock/demo only — not scored”** |
| **P8B-AUD-002** | Mock penalty ambiguous | Mock **only** in `A_mock`; **never** top-k; audit-only per-source numbers; no numeric ingredient score when mock-only |
| **P8B-AUD-003** | Prohibited claim veto underspecified | `prohibited_claim` → v2 **0**, `claim_blocked=true`, block v2-gated claim generation; unsafe_therapeutic → cap **25** + review flag |
| **P8B-AUD-004** | Missing total_score equality tests | Golden-file **REG-V2-001–032**: byte `total_score`, rank order, absent/ignored shadow, API backward compat |
| **P8B-AUD-005** | Strong band from heuristics alone | **SH-01–SH-09**: ≥2 independent non-mock sources, ≥1 RCT/meta with usable abstract, no registry/title-only uplift |

Full detail: [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md).

## Updated future implementation gate

Implementation of `evidence_score_v2` **must not begin** until:

1. Phase 9 planning reviewed (this document + P1 resolution).
2. P1 resolutions incorporated into implementation spec (no contradicting behaviour).
3. Golden baselines prepared for `canonical_v1` ranked output.
4. All tests in P1 resolution **Updated future test checklist** + proposal §9 planned in implementation PR.
5. UI/UX warning requirements specified in P1 resolution implemented **before** shadow visible to non-developer users.
6. Separate phase sign-off for anything beyond shadow mode.

**Rollout order (future, mandatory):**

```text
1. EVIDENCE_SCORING_MODE=disabled     ← production + CI (current)
2. EVIDENCE_SCORING_MODE=shadow       ← compute v2, store shadow, no rank change
3. EVIDENCE_SCORING_MODE=experimental ← opt-in total_score_experimental only
4. RANKING_MODE=experimental          ← separate sign-off; never default
```

## Updated future test checklist

See [EVIDENCE_SCORING_V2_P1_RESOLUTION.md § Updated future test checklist](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md#updated-future-test-checklist).

**Priority additions from Phase 9:**

- `test_total_score_unchanged_v2_disabled` (REG-V2-001)
- `test_ranking_order_unchanged_v2_disabled` (REG-V2-010)
- `test_evidence_score_v2_shadow_absent_when_disabled` (REG-V2-020)
- `test_mock_only_returns_null_v2_score` (P8B-AUD-001)
- `test_strong_band_requires_two_non_mock_sources` (P8B-AUD-005)
- `test_prohibited_claim_sets_claim_blocked` (P8B-AUD-003)

## Updated future UI/UX warning requirements

See [EVIDENCE_SCORING_V2_P1_RESOLUTION.md § Updated future UI/UX warning requirements](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md#updated-future-uiux-warning-requirements).

## Relationship to prior phases

| Phase | Relevance |
|-------|-----------|
| Phase 6 | Quality assessments remain screening-only until implementation + sign-off |
| Phase 7 | Dashboard “not scoring” pattern extended for v2 null/mock-only |
| Phase 8 Option B | Parent design; P1 issues now resolved in Phase 9 |
| Phase 8 Option A | Frontend regression tests unchanged |

## Critical invariants (confirmed unchanged)

| Invariant | Status |
|-----------|--------|
| `canonical_v1` weights | Unchanged |
| `total_score` calculation | Unchanged |
| Ranking order | Unchanged |
| Evidence quality → scoring | Not wired |
| Backend application code | Unchanged (Phase 9) |
| Frontend application code | Unchanged (Phase 9) |
| `evidence_score_v2` | Not implemented |
| No real LLM | Confirmed |
| No scraping | Confirmed |
| No pilot loop | Confirmed |

## Explicit baseline statements

- **`evidence_score_v2` remains unimplemented.**
- **`canonical_v1` remains the active scoring baseline** for `total_score` and ranking.
- **Future implementation must be disabled-by-default and shadow-first.**

## P2 issues (carried forward — not in Phase 9 scope)

Unresolved in Phase 9; track for implementation workshop:

| ID | Notes |
|----|-------|
| P8B-AUD-008 | No automated “no customer claims from v2” test — add with export guards |
| P8B-AUD-009 | `formulation_context_missing` score distribution |
| P8B-AUD-010 | Observation-level prohibited override (proposal §11 Q2) |

## Next phase

**Phase 10** — Implementation readiness (planning) — [PHASE_10_PLANNING.md](PHASE_10_PLANNING.md) (completed).

**Phase 11+** — Golden baselines, then v2 code — see [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md).

---

*Phase 9 planning documentation only. No application code modified.*
