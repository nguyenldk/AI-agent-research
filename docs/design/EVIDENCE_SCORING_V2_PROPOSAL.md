# Evidence Scoring V2 — Design Proposal

**Version:** draft proposal (planning only)  
**Status:** Not implemented · Disabled by default · Does not replace `canonical_v1`  
**Audience:** Engineering, product, regulatory review  

Related: [PHASE_8_OPTION_B.md](../build/PHASE_8_OPTION_B.md) · [PHASE_9_PLANNING.md](../build/PHASE_9_PLANNING.md) · [PHASE_10_PLANNING.md](../build/PHASE_10_PLANNING.md) · **[EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md)** (normative P1 fixes) · **[EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md)** (implementation readiness — **use §7.2 here, not below**) · [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md) · Phase 6 quality assessments · `canonical_v1` in `backend/app/scoring/weights.py`

---

## 1. Executive summary

This document proposes **`evidence_score_v2`** — a future **optional, conservative, auditable** method for computing the evidence dimension from persisted Phase 5–6 outputs. It is designed to **inform** the existing 25% evidence weight in `canonical_v1` only when explicitly enabled under an experimental rubric version.

**`canonical_v1` must remain the production and mock baseline until a separate phase signs off a new rubric.**

The proposal separates five sub-components:

1. **Source quality** — hierarchy from `evidence_level` / `study_type`
2. **Fasting-drink relevance** — from `fasting_relevance`, `directness`, grounded observations
3. **Consistency / uncertainty** — from `uncertainty_flags` and assessment spread
4. **Claim safety** — from `claim_safety_level` (penalties and caps)
5. **Mock/demo penalty** — hard ceiling so mock sources never increase real evidence score

No code in this document is implemented. This is a design artifact for a future gated phase.

---

## 2. Why `canonical_v1` should remain unchanged for now

| Reason | Detail |
|--------|--------|
| **Signed-off baseline** | Phases 0–2 established and signed off `canonical_v1` weights and ranking behaviour. Changing it retroactively breaks audit comparability across runs. |
| **Evidence pipeline is young** | Phase 6 uses heuristic title/abstract classification, not full-text review. Wiring it directly into ranking risks overconfidence from metadata-only records. |
| **Mock/demo default** | Default `RETRIEVAL_MODE=mock` means most runs contain illustrative sources. Scoring must not treat mock evidence as substantiation. |
| **Regulatory safety** | Australian food/supplement claims require human substantiation standards FSANZ/TGA teams would review separately. Automated scoring must not imply regulatory proof. |
| **Separation of concerns** | `canonical_v1` evidence_score today reflects agent rubric grades in dossiers/ranking agents. Phase 6 quality assessments were explicitly **visibility and screening**, not ranking input. |
| **Reversibility** | Keeping v1 frozen allows shadow v2 comparison without silently reordering ingredients. |

**Recommendation:** Ship v2 only as `evidence_v2_preview` (shadow) first, then `evidence_adjusted_experimental` (opt-in total), then — if ever — `canonical_v2_candidate` with full sign-off.

---

## 3. Future evidence scoring layer — design properties

| Property | Requirement |
|----------|-------------|
| **Optional** | Gated by env/config, e.g. `EVIDENCE_SCORING_MODE=disabled` (default) \| `shadow` \| `experimental` |
| **Transparent** | Persist `evidence_score_v2_breakdown` JSON per ingredient: sub-scores, source_ids, flags, version |
| **Conservative** | Caps, floors, and penalties; never infer efficacy from registry metadata |
| **Reversible** | Disable flag restores v1-only behaviour instantly; shadow mode never changes rank |
| **Auditable** | Immutable log: rubric version, assessment_ids used, excluded sources and why |
| **Disabled by default** | Production and CI use `canonical_v1` only unless explicit experimental flag |

### Proposed config (future)

```text
SCORING_RUBRIC_VERSION=canonical_v1          # default — unchanged
EVIDENCE_SCORING_MODE=disabled               # disabled | shadow | experimental
EVIDENCE_SCORING_VERSION=evidence_v2_preview # only when mode != disabled
```

- **`disabled`** — ignore v2 entirely (current behaviour)
- **`shadow`** — compute v2 evidence dimension, store alongside v1, **do not** change `total_score` or rank
- **`experimental`** — replace only `evidence_score` input with v2-derived value in a **separate** `total_score_experimental`; canonical rank unchanged unless `RANKING_MODE=experimental` (future, explicit)

---

## 4. Input mapping — how Phase 5–6 fields inform v2

### 4.1 Primary inputs: `EvidenceQualityAssessment`

One assessment per source per ingredient. Aggregation is **per ingredient**, across all assessments linked to that ingredient.

| Field | Proposed v2 use |
|-------|-----------------|
| `evidence_level` | **Source quality band** — maps to base quality multiplier (see §6) |
| `study_type` | Refines quality within level (e.g. meta-analysis > single RCT) |
| `confidence_score` | Weights assessment in aggregation; capped; reduced by uncertainty |
| `claim_safety_level` | **Claim safety multiplier** — penalties for therapeutic/prohibited/metadata/mock |
| `uncertainty_flags` | **Consistency/uncertainty penalties** — multiplicative reductions |
| `is_mock` | **Hard mock penalty** — excludes from quality uplift or caps at mock band |
| `source_type` | Context for registry vs literature; registry never proves efficacy |
| `human_relevance` | Gates human evidence bands; `registry_only` → metadata band |
| `fasting_relevance` | **Relevance sub-score** — low/moderate/high for fasting-drink use |
| `safety_relevance` | Down-weights or flags when safety signals present (does not replace safety_score) |
| `directness` | Penalizes `registry_metadata_only`, rewards direct human outcome relevance |

### 4.2 Secondary inputs: `GroundedEvidenceObservation`

Used for **relevance and consistency**, not as a substitute for quality classification.

| Field | Proposed v2 use |
|-------|-----------------|
| `observation_type` | Weight fasting_relevance / formulation_relevance observations higher for relevance sub-score |
| `statement` | Re-run claim safety scan at observation level (already done in Phase 6 for sources) |
| `source_ids` | Must resolve to assessments; orphan observations reduce consistency |
| `confidence` | Small boost to relevance sub-score if sources pass quality gates |
| `is_mock` | Observations from mock sources cannot increase relevance sub-score |
| `limitations` | Additional uncertainty penalty if non-empty |

### 4.3 Tertiary inputs: `EvidenceSourceSummary`

| Field | Proposed v2 use |
|-------|-----------------|
| `is_mock` | Exclude from non-mock aggregation pools |
| `source_type` | pubmed vs clinical_trials informs registry handling |
| `title` / `citation_text` | Audit trail only in v2; classification already in assessments |

**Rule:** v2 must **not** re-parse raw sources differently from Phase 6 without versioning Phase 6 logic. Scoring reads **persisted assessments** from the run record.

---

## 5. Hard safety rules (non-negotiable)

These rules apply to any future implementation. Violating any rule is a **blocking defect**.

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| SR-01 | `mock_demo` / `is_mock=true` **must never increase** real evidence score vs a no-evidence baseline | Mock band cap ≤ 15/100; excluded from max() aggregation for non-mock pool |
| SR-02 | `metadata_only` claim level **must not** be treated as proof of efficacy | Cap source contribution ≤ metadata band (≤ 35/100) |
| SR-03 | `registry_record` evidence level **must not** prove efficacy | Treat as metadata band; `human_relevance=registry_only` |
| SR-04 | `prohibited_claim` **must penalize or block** claim use | Claim safety multiplier = 0.0 for that source; ingredient claim_safety floor |
| SR-05 | `unsafe_therapeutic_claim` **must penalize or block** | Multiplier ≤ 0.25; flag for compliance review |
| SR-06 | `disease_context_only` flag **must reduce** fasting-drink relevance | Relevance multiplier × 0.5 (min) |
| SR-07 | `no_human_data_detected` **must reduce** confidence | Confidence cap ≤ 0.35 for that source contribution |
| SR-08 | `conflicting_evidence_possible` **must prevent overconfidence** | Ingredient-level confidence cap ≤ 0.55; no “strong human” band |
| SR-09 | Live retrieval **must not** run in v2 unit tests | Tests use fixtures only; `RETRIEVAL_MODE=mock` or disabled |
| SR-10 | v2 **disabled by default** | CI and production default: no v2 in `total_score` |

### Claim safety multipliers (draft)

| `claim_safety_level` | Multiplier `M_claim` |
|----------------------|----------------------|
| `safe_structure_function` | 1.00 |
| `cautious_support` | 0.90 |
| `insufficient_evidence` | 0.70 |
| `metadata_only` | 0.40 |
| `mock_demo` | 0.15 |
| `unsafe_therapeutic_claim` | 0.20 |
| `prohibited_claim` | 0.00 |

Sources with `M_claim = 0` still appear in audit output but contribute **0** to v2 evidence score.

---

## 6. Scoring bands (0–100 scale for evidence dimension)

Bands describe **ingredient-level** evidence strength after aggregation. Labels are for dashboard/audit — not regulatory grades.

| Band | Score range | Criteria (all must be considered) |
|------|-------------|-----------------------------------|
| **Strong human evidence** | 75–100 | ≥1 non-mock source with human clinical level ≥ RCT/observational; no `prohibited_claim`; no `conflicting_evidence_possible`; fasting relevance moderate+; mock excluded from uplift |
| **Moderate human evidence** | 55–74 | Human study signals but indirect fasting match, or mixed uncertainty flags |
| **Weak / indirect evidence** | 35–54 | Mechanistic, animal/in vitro, or human evidence with low directness / non-fasting context |
| **Metadata-only evidence** | 15–34 | Registry, unknown metadata, `metadata_only` claim level — screening only |
| **Mock / demo evidence** | 0–14 | Any run where only mock sources contribute; mock never lifts above this band |
| **Unsafe / prohibited claim evidence** | 0–25 (cap) | Any `prohibited_claim` or dominant `unsafe_therapeutic_claim` — score capped regardless of other sources |

**Band selection:** Use **minimum** of (computed score, band cap from worst offending source/claim). Conservative aggregation.

---

## 7. Draft formula — `evidence_score_v2` (not implemented)

### 7.1 Per-source contribution

For each `EvidenceQualityAssessment` `a` for ingredient `i`:

```text
Q(a)  = evidence_level_base[a.evidence_level]     # 0.0–1.0, see table below
R(a)  = relevance_factor(a.fasting_relevance, a.directness, flags)  # 0.0–1.0
U(a)  = uncertainty_factor(a.uncertainty_flags)   # 0.0–1.0, multiplicative penalties
C(a)  = min(a.confidence_score, confidence_cap(flags))            # 0.0–0.60
M(a)  = claim_safety_multiplier(a.claim_safety_level)             # §5
P(a)  = mock_penalty(a.is_mock, a.evidence_level)                 # 0.0 if mock caps; else 1.0

source_contribution(a) = Q(a) × R(a) × U(a) × C(a) × M(a) × P(a)
```

If `a.is_mock` or `a.evidence_level == mock_demo`: **`P(a) = 0`** for purposes of raising score above mock band (mock pool tracked separately).

#### Evidence level base `Q(a)` (draft)

| `evidence_level` | Q base |
|------------------|--------|
| `systematic_review_or_meta_analysis` | 0.95 |
| `randomized_controlled_trial` | 0.88 |
| `human_clinical_study` | 0.82 |
| `observational_human_study` | 0.72 |
| `mechanistic_human_evidence` | 0.55 |
| `animal_or_in_vitro` | 0.40 |
| `review_or_background` | 0.45 |
| `registry_record` | 0.25 |
| `unknown_or_metadata_only` | 0.20 |
| `mock_demo` | 0.10 |

#### Relevance factor `R(a)` (draft)

| `fasting_relevance` | `directness` | R |
|---------------------|--------------|---|
| high | direct human outcome | 1.00 |
| moderate | indirect | 0.85 |
| low | registry_metadata_only | 0.50 |
| low | + `disease_context_only` flag | 0.35 |

Grounded observations of type `fasting_relevance` with resolved non-mock sources: `R_obs boost ≤ +0.05` (small, bounded).

#### Uncertainty factor `U(a)` (draft, multiplicative)

Start `U = 1.0`, then multiply:

| Flag | Factor |
|------|--------|
| `no_human_data_detected` | × 0.65 |
| `disease_context_only` | × 0.50 |
| `non_fasting_context` | × 0.75 |
| `no_abstract` | × 0.80 |
| `metadata_only` | × 0.55 |
| `conflicting_evidence_possible` | × 0.60 |
| `dose_not_established` | × 0.90 |
| `safety_signal_possible` | × 0.85 |
| `mock_source` | × 0.20 |

Floor: `U ≥ 0.10`.

### 7.2 Ingredient-level aggregation

> ### ⛔ DO NOT IMPLEMENT THE WITHDRAWN FORMULA BELOW
>
> | Rule | Requirement |
> |------|-------------|
> | **DO NOT IMPLEMENT** | `S_raw = max(S_mock, S_real × O)` or any variant that lets mock sources set a positive ingredient numeric score |
> | **Historical only** | Withdrawn draft in the collapsible block is retained for audit context — not normative |
> | **Normative implementation** | [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §1.2](EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#12-normative-aggregation-implement-in-phase-12) and [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md) |
> | **Mock-only runs** | `evidence_score_v2 = null`, band `mock_demo_not_scored` — not a numeric score |
> | **Mock sources** | Must **never** enter `A_real` or top-k aggregation |
> | **Phase 12 module** | `app/scoring/evidence_v2.py` implements the safe rules; disabled by default; not wired to ranking/API/UI |

> **⚠ SUPERSEDED (P9-AUD-001)** — The formula block previously in this section used `S_raw = max(S_mock, S_real × O)`, which can assign a **positive numeric score** on mock-only runs. **Do not implement.**  
> **Normative replacement:** [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §1.2](EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md#12-normative-aggregation-implement-in-phase-12) and [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md) (mock-only → `evidence_score_v2 = null`, `S_raw = S_real × O` only when `|A_real| > 0`).

Split assessments into **non-mock pool** `A_real` and **mock pool** `A_mock` (mock never enters top-k or `A_real`).

**Safe summary (implement Phase 12+ only):**

```text
if |A_real| == 0:
  evidence_score_v2 = null
  evidence_score_v2_band = "mock_demo_not_scored"
else:
  S_real = weighted_top_k_mean(source_contribution(a) for a in A_real, k=3)
  O = observation_consistency_factor(grounded_observations, A_real)
  S_raw = S_real × O
  apply prohibited_claim → score 0, claim_blocked=true
  apply unsafe_therapeutic_claim → cap ≤ 25, claim_review_required=true
  apply band caps + SH-01–SH-09 for strong_human_evidence
  evidence_score_v2 = round(100 × S_capped, 1)
```

<details>
<summary>Withdrawn draft (historical — DO NOT USE)</summary>

```text
# WITHDRAWN — UNSAFE
S_mock = min(0.14, max(source_contribution(a) for a in A_mock) if A_mock else 0)
S_raw = max(S_mock, S_real × O)
evidence_score_v2 = round(100 × S_capped, 1)  # positive mock-only scores possible
```

</details>

### 7.3 Relationship to `canonical_v1` total_score

**Default (unchanged):**

```text
total_score = 0.25 × evidence_score_v1 + ...   # canonical_v1 agent rubric
```

**Shadow mode (future):**

```text
evidence_score_v2_shadow = computed per implementation plan §1.2 (not superseded §7.2 draft)
total_score unchanged
```

**Experimental mode (future, explicit flag):**

```text
total_score_experimental =
  0.25 × evidence_score_v2 +
  0.20 × fasting_relevance_score +
  ... (all other dimensions from canonical_v1 agents, unchanged)
```

Ranking for production continues to use `total_score` from `canonical_v1` until a future sign-off enables experimental ranking.

---

## 8. Comparing v1 vs v2 without changing production ranking

| Mechanism | Description |
|-----------|-------------|
| **Shadow scoring** | Compute and persist `evidence_score_v2_shadow` on each run; no API field used by rank sort |
| **Side-by-side display** | Dashboard column: `evidence (v1)` \| `evidence (v2 preview)` \| delta; banner: “Experimental — not used for ranking” |
| **Experimental flag** | `EVIDENCE_SCORING_MODE=experimental` + `RANKING_MODE=canonical_v1` (default) |
| **Audit report** | Export JSON/CSV: per ingredient rank v1, rank v2 experimental, delta, excluded sources, rule triggers |
| **No default ranking changes** | CI assertion: with default config, ranked endpoint order identical to pre-v2 baseline |

### Suggested persisted fields (future schema — not added now)

```json
{
  "scoring_rubric_version": "canonical_v1",
  "evidence_scoring_version": "evidence_v2_preview",
  "evidence_score_v1": 72.0,
  "evidence_score_v2_shadow": 48.5,
  "evidence_score_v2_breakdown": { "...": "..." },
  "total_score_experimental": null
}
```

---

## 9. Required future tests before implementation

All must pass in a future implementation phase. **None are added in Phase 8 Option B.**

**Phase 9 extension:** P1 audit resolutions add golden-file regression tests (REG-V2-001–032) and mock-only null-score behaviour. See [EVIDENCE_SCORING_V2_P1_RESOLUTION.md § P8B-AUD-004](EVIDENCE_SCORING_V2_P1_RESOLUTION.md#p8b-aud-004--missing-explicit-total_score-equality-test-when-v2-disabled) and [§ Updated future test checklist](EVIDENCE_SCORING_V2_P1_RESOLUTION.md#updated-future-test-checklist).

### Backend unit tests

| Test | Assertion |
|------|-----------|
| `test_canonical_v1_unchanged_when_v2_disabled` | Default config → identical `total_score` and weights |
| `test_evidence_v2_disabled_by_default` | No v2 fields in ranked output unless mode enabled |
| `test_mock_sources_cannot_increase_score` | Run with only mock assessments → v2 ≤ 14 |
| `test_metadata_only_cannot_produce_high_score` | Registry-only ingredient → v2 ≤ 35 |
| `test_registry_cannot_prove_efficacy` | `registry_record` alone → band metadata-only |
| `test_prohibited_claim_blocks_contribution` | `prohibited_claim` → source contribution 0 |
| `test_unsafe_therapeutic_penalized` | `unsafe_therapeutic_claim` → v2 capped ≤ 25 |
| `test_disease_context_reduces_relevance` | `disease_context_only` → R ≤ 0.35 |
| `test_no_human_data_reduces_confidence` | Flag present → confidence contribution capped |
| `test_conflicting_evidence_prevents_strong_band` | Flag present → band ≠ strong human |
| `test_no_live_retrieval_in_v2_tests` | All v2 tests use fixtures; no HTTP to PubMed/CT.gov |
| `test_ranking_unchanged_unless_experimental_flag` | Default → ranked order byte-identical to v1 baseline |

### Regression tests

| Test | Assertion |
|------|-----------|
| Phase 2 pipeline regression | 8-agent mock pipeline still completes |
| Phase 5/6 regression | Grounding + quality assessments unchanged when v2 disabled |
| Scoring regression | Existing `test_scoring.py` passes without modification |

### Frontend tests (future)

| Test | Assertion |
|------|-----------|
| Shadow column renders with experimental banner | When v2 shadow present |
| v2 never shown without version label | Always shows `evidence_v2_preview` |
| No implication that v2 affects rank | Copy matches Phase 7 not-scoring pattern |

---

## 10. Regulatory and claims safety notes

- v2 is an **internal screening aid**, not FSANZ/TGA substantiation.
- Dashboard must continue to show mock/demo and metadata-only warnings (Phase 7 pattern).
- `prohibited_claim` assessments must surface prominently — v2 must not silently absorb them into a neutral score.
- Structure/function positioning only; therapeutic claims remain out of scope for positive scoring.

---

## 11. Open questions (for future sign-off)

1. Should `evidence_profiles.overall_grade` (legacy agent grade) merge with v2 or remain parallel?
2. Should observation-level prohibited text override ingredient-level score entirely? *(Partially resolved: ingredient `prohibited_claim` → v2=0 + `claim_blocked` — see [P1 resolution § P8B-AUD-003](EVIDENCE_SCORING_V2_P1_RESOLUTION.md#p8b-aud-003--prohibited-claim-ingredient-level-veto-underspecified); observation-only edge cases remain P2 P8B-AUD-010.)*
3. Minimum number of independent non-mock sources required for “moderate human” band? *(Strong band: ≥2 non-mock resolved in [P8B-AUD-005](EVIDENCE_SCORING_V2_P1_RESOLUTION.md#p8b-aud-005--strong-human-band-reachable-from-title-heuristics-alone); moderate band TBD in workshop.)*
4. Should experimental ranking ever be enabled automatically on pilot data?

**Recommendation:** Resolve remaining items in a workshop before any implementation PR. **P1 issues P8B-AUD-001–005 are resolved in Phase 9** — [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md).

---

## 12. Document control

| Field | Value |
|-------|-------|
| Phase | 8 Option B (design) · 9 (P1) · 10 (implementation readiness, planning only) |
| Implements code | **No** |
| Replaces `canonical_v1` | **No** |
| P1 resolutions | [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md) |
| Implementation plan | [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md) |
| Golden baseline plan | [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md) |
| Scoring code | **Not started** (Phase 11+ golden tests first) |

---

*Design proposal only. No application code, migrations, or scoring behaviour changed.*
