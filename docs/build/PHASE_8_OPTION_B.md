# Phase 8 Option B — Evidence-Informed Scoring Design (Planning Only)

## Status

**Planning / design only — not implemented, not signed off.**

Phase 8 Option B defines a **future optional** evidence scoring layer. It does **not** change production behaviour, `canonical_v1`, `total_score`, ranking order, backend code, or frontend code.

| Item | Status |
|------|--------|
| Implementation | **Not started** |
| `canonical_v1` | **Unchanged** (production baseline) |
| `evidence_score_v2` | **Proposed only** — disabled by default |
| Backend / frontend code | **Unchanged** |
| Phase 9 | **Planning completed** — [PHASE_9_PLANNING.md](PHASE_9_PLANNING.md) · [P1 resolution](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) (no implementation) |

## Objective

Design a safe, auditable path for **future** use of Phase 5–6 evidence artifacts (`evidence_sources`, `grounded_observations`, `evidence_quality_assessments`) to inform the **evidence dimension only** — without contaminating the signed-off `canonical_v1` scoring baseline or silently changing rankings.

Detailed proposal: [../design/EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md)

## Why this phase exists

Phases 4–7 built retrieval, grounding, quality assessment, and dashboard visibility. Phase 6 explicitly stopped before wiring quality assessments into scoring. Phase 8 Option A added frontend regression tests without touching scoring.

Option B answers: **if** the team later chooses evidence-informed scoring, **how** should it be done safely?

This phase produces documentation and design constraints only — no code, migrations, LLM calls, scraping, or pilot loop.

## Design principles

1. **`canonical_v1` remains the production/mock baseline** until an explicit future phase approves a new rubric version.
2. **Evidence-informed scoring is optional, experimental, and disabled by default** (`SCORING_RUBRIC_VERSION=canonical_v1`).
3. **Conservative by default** — metadata and mock sources cannot inflate scores; prohibited claims penalize or block.
4. **Transparent and auditable** — every sub-score component logged with source IDs, flags, and version tag.
5. **Reversible** — shadow scoring and side-by-side comparison before any ranking switch.
6. **No LLM in scoring** — deterministic heuristics only, consistent with Phase 6.

## What was produced

| Deliverable | Purpose |
|-------------|---------|
| [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) | Full technical design: formula draft, bands, safety rules, comparison strategy, required tests |

## Proposed future version identifiers

When implemented (not now), use explicit version tags — never overwrite `canonical_v1`:

| Identifier | Role |
|------------|------|
| `canonical_v1` | Current production baseline (unchanged) |
| `evidence_v2_preview` | Shadow evidence dimension only — no `total_score` change |
| `evidence_adjusted_experimental` | Optional experimental total using v2 evidence dimension + canonical_v1 weights for other dimensions |
| `canonical_v2_candidate` | Future full rubric candidate requiring separate sign-off |

## Scope boundaries (this phase)

### In scope (documentation)

- Evidence scoring layer design
- Safety rules and scoring bands
- Shadow comparison strategy
- Required future tests checklist
- Regulatory-safe claims constraints

### Out of scope (explicitly not done)

- Implementing `evidence_score_v2` or changing `total_score`
- Changing ranking order or formula building
- Backend / frontend / migration changes
- Real LLM, scraping, pilot loop, live retrieval in tests
- Phase 9 features

## Relationship to existing phases

| Phase | Relevance to Option B |
|-------|----------------------|
| Phase 5 | `grounded_observations` + `evidence_sources` provide source-linked inputs |
| Phase 6 | `evidence_quality_assessments` provide per-source classifications (currently not scoring) |
| Phase 7 | Dashboard already displays evidence read-only with not-scoring notices |
| Phase 8 Option A | Frontend tests guard UI; scoring still unchanged |

## Critical invariants (confirmed unchanged)

| Invariant | Status |
|-----------|--------|
| `canonical_v1` weights | Unchanged |
| `total_score` calculation | Unchanged |
| Ranking order | Unchanged |
| Evidence quality → scoring | **Not wired** |
| Backend agent logic | Unchanged |
| Backend retrieval logic | Unchanged |
| No real LLM | Confirmed |
| No scraping | Confirmed |
| No pilot loop | Confirmed |

## Future implementation gate (not this phase)

Before any code change, a future phase must:

1. Pass all tests listed in [EVIDENCE_SCORING_V2_PROPOSAL.md § Required future tests](../design/EVIDENCE_SCORING_V2_PROPOSAL.md#required-future-tests-before-implementation)
2. Run shadow scoring on historical runs and produce audit report
3. Obtain separate sign-off for `evidence_adjusted_experimental` or `canonical_v2_candidate`
4. Update dashboard with explicit experimental flag and side-by-side display

## Phase 9

**Planning completed** (documentation only). See [PHASE_9_PLANNING.md](PHASE_9_PLANNING.md). Implementation not started.

---

*Planning documentation only. No application code modified.*
