# Phase 10 — Implementation Readiness (Planning Only)

## Status

**Planning completed · Not implemented**

| Item | Status |
|------|--------|
| Phase 10 objective | Implementation-readiness plan for future `evidence_score_v2` |
| `evidence_score_v2` | **Not implemented** *(at Phase 10 close — historical)* |
| `canonical_v1` | **Active** (unchanged) |

> **Clarification (post–Phase 12):** Phase 10 produced implementation-readiness docs only. The v2 **calculation module** was implemented in Phase 12 (`app/scoring/evidence_v2.py`), disabled by default, and not wired to product behaviour.
| `total_score` | **Unchanged** |
| Ranking | **Unchanged** |
| Evidence quality → scoring | **Not wired** |
| Backend / frontend / DB / runtime | **Unchanged** |

## Objective

Prepare a **careful, gated path** to future `evidence_score_v2` implementation by resolving or specifying all carried-forward Phase 9 audit items **without writing scoring, API, UI, or migration code**.

## Carried-forward issues resolved in Phase 10

| ID | Issue | Resolution document |
|----|-------|---------------------|
| **P9-AUD-001** | Proposal §7.2 superseded unsafe `S_raw = max(S_mock, S_real × O)` | [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §1](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#1-superseded-formula-cleanup) + strikethrough in [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) §7.2 |
| **P9-AUD-003** | Export/claim guard tests unspecified | [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §4](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#4-export-and-claim-guard-test-specification-p9-aud-003) |
| **P9-AUD-004** | Golden baseline not automated | [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md) |
| **P9-AUD-005** | Score distribution + observation override edge cases | [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §5](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#5-score-distribution-and-observation-override-p9-aud-005) |

## Deliverables

| Document | Purpose |
|----------|---------|
| [PHASE_10_PLANNING.md](PHASE_10_PLANNING.md) | This file — phase summary |
| [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md) | Normative implementation spec: formula, API shape, UI copy, storage, phase split |
| [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md) | Golden capture strategy and REG-V2 test batches |
| [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) | §7.2 marked superseded; points to safe aggregation |
| [README.md](../../README.md) | Phase 10 planning status |

## Recommended future phase split

| Phase | Scope | v2 in `total_score`? | Rank change? |
|-------|--------|----------------------|--------------|
| **11** | Golden baseline tests only (REG-V2-001–032 subset) | No | No |
| **12** | Pure v2 calculation module, disabled by default | No | No |
| **13** | Shadow API/UI exposure (`EVIDENCE_SCORING_MODE=shadow`) | No | No |
| **14** | Export/claim guard integration | No (guards only) | No |
| **15+** | `canonical_v2_candidate` evaluation (separate sign-off) | Opt-in experimental only | Separate sign-off |

Detail: [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §7](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#7-phase-split-recommendation).

## Implementation gate (updated)

Before Phase 12 (any v2 calculation code):

1. Phase 9 P1 resolution signed off ✓  
2. Phase 10 implementation plan reviewed ✓ (this phase)  
3. Phase 11 golden baselines captured and merged  
4. REG-V2 Batch A tests green in CI  

Before Phase 13 (API/UI shadow):

5. REG-V2 Batches B–C green  
6. UI copy implemented per implementation plan §6  

Before Phase 14 (export/claim guards):

7. REG-V2 Batch D (export guards) green  
8. No customer-facing claim text from v2 without compliance review path  

## Explicit baseline statements

- **`evidence_score_v2` remains unimplemented.**
- **`canonical_v1` remains the active scoring baseline.**
- **Future implementation: disabled-by-default · shadow-first · golden-regression-first (Phase 11 before Phase 12).**

## Next phase

**Phase 11** — Golden baseline capture and REG-V2 regression tests only (no v2 scoring module).

---

*Phase 10 planning documentation only. No application code modified.*
