# Evidence Scoring V2 — P1 Design Resolution (Phase 9)

**Version:** 1.0 (planning resolution)  
**Status:** Planning only · **Not implemented** · Does not change runtime behaviour  
**Resolves:** P8B-AUD-001 through P8B-AUD-005 from [PHASE_8_OPTION_B_SIGNOFF.md](../build/PHASE_8_OPTION_B_SIGNOFF.md)  
**Parent design:** [EVIDENCE_SCORING_V2_PROPOSAL.md](EVIDENCE_SCORING_V2_PROPOSAL.md)  
**Phase plan:** [PHASE_9_PLANNING.md](../build/PHASE_9_PLANNING.md)

---

## Executive summary

Phase 9 resolves all **P1** audit findings from Phase 8 Option B before any `evidence_score_v2` code is written. This document is **normative for future implementation** and **non-binding on current production**, which remains **`canonical_v1` only**.

| Statement | Value |
|-----------|--------|
| `evidence_score_v2` | **Not implemented** |
| `canonical_v1` | **Active** (production and mock baseline) |
| `total_score` | **Unchanged** |
| Ranking | **Unchanged** |
| Evidence quality → scoring | **Not wired** |
| Future rollout | **Disabled by default · shadow-first** |

---

## P1 issue-by-issue resolution

### P8B-AUD-001 — Mock-only `S_raw` can be >0 and may mislead users

**Problem:** Draft formula §7.2 allows `S_mock = min(0.14, max(...))` when `|A_real| == 0`, producing a positive numeric `evidence_score_v2` (up to 14) from demo data alone. Users may interpret this as substantiated evidence strength.

**Resolution — mock-only evidence score behaviour**

| Field | Mock-only run (`|A_real| == 0`, `|A_mock| > 0`) | Mixed run (`|A_real| > 0`) |
|-------|--------------------------------------------------|----------------------------|
| `evidence_score_v2` (numeric) | **`null`** | Computed from `A_real` only; mock does not increase numeric score |
| `evidence_score_v2_band` | **`mock_demo_not_scored`** | Worst applicable band from real pool + caps |
| `evidence_score_v2_display` | **Display-only label:** `"Mock/demo only — not scored"` | Numeric score + band label |
| `S_mock` (internal audit) | May be computed **audit-only** (0.0–0.14) in breakdown JSON; **never** surfaced as primary score | Same; informational in breakdown only |
| Comparison to v1 | No delta shown when v2 numeric is `null` | Delta only when both v1 and v2 numeric present |

**Formula amendment (future, not implemented):**

```text
if |A_real| == 0:
  evidence_score_v2 = null
  evidence_score_v2_band = "mock_demo_not_scored"
else:
  S_raw = S_real × O   # remove max(S_mock, S_real × O) for ingredient numeric
  evidence_score_v2 = round(100 × apply_band_caps(S_raw, ...), 1)
```

**Recommended safest option:** **`null` numeric + explicit non-scored band + display-only audit breakdown.**  
Rationale: A numeric score (even 0 or capped 14) invites comparison with `canonical_v1` evidence dimension and implies measurement. `null` with explicit copy matches Phase 7 “not scoring” pattern and prevents dashboard sort/filter on mock strength.

---

### P8B-AUD-002 — Mock penalty semantics ambiguous

**Problem:** Unclear whether mock sources participate in aggregation, top-k, or customer-visible scores.

**Resolution — mock source handling (normative)**

| Rule ID | Rule |
|---------|------|
| MP-01 | Mock assessments (`is_mock=true` or `evidence_level=mock_demo` or `claim_safety_level=mock_demo`) are assigned **only** to pool `A_mock` at ingest. |
| MP-02 | Mock sources **must never** enter `A_real` or non-mock top-k aggregation. |
| MP-03 | `source_contribution(a)` for `a ∈ A_mock` is computed **audit-only** (for breakdown JSON); it **must not** increase `S_real`, `S_raw`, or ingredient `evidence_score_v2`. |
| MP-04 | Top-k weighted mean (k=3) applies **only** to `A_real`. |
| MP-05 | Grounded observations with `is_mock=true` **cannot** boost relevance (`R_obs boost = 0`). |
| MP-06 | `EvidenceSourceSummary.is_mock=true` excludes source from `A_real` even if assessment misclassified (defence in depth). |

**Numeric vs display vs null**

| Context | Mock contribution |
|---------|-------------------|
| Per-source in breakdown | Numeric audit field `mock_source_contribution_audit` (0.0–0.14 cap) |
| Ingredient `evidence_score_v2` when mock-only | **`null`** (see P8B-AUD-001) |
| Ingredient `evidence_score_v2` when real sources exist | Mock **ignored** for numeric; band may still note `"includes_mock_sources_for_demo"` in breakdown flags |
| UI primary column | Never show mock audit number as “Evidence score”; show **“Mock/demo only — not scored”** when mock-only |

**Recommended safest option:** **Exclude mock from real pools entirely; null ingredient score when mock-only; audit-only per-source numbers in breakdown.**

---

### P8B-AUD-003 — Prohibited claim ingredient-level veto underspecified

**Problem:** Proposal caps unsafe/prohibited at ≤25 band but does not define ingredient-level veto, claim blocking, or export guards.

**Resolution — ingredient-level veto logic**

**Trigger:** Any `EvidenceQualityAssessment` or `GroundedEvidenceObservation` for ingredient `i` with `claim_safety_level == prohibited_claim` **after** Phase 6 classification (including observation-level re-scan per proposal §4.2).

| Action | Behaviour |
|--------|-----------|
| Per-source `M_claim` | `0.00` — source contributes **0** to aggregation (unchanged SR-04) |
| Ingredient `evidence_score_v2` | **`0.0`** (not cap at 25) |
| Ingredient `evidence_score_v2_band` | **`unsafe_prohibited_claim`** |
| `claim_blocked` | **`true`** on ingredient scoring record |
| `claim_block_reason` | Persist enum: `prohibited_claim_detected` + `source_ids` / `observation_ids` |
| Customer-facing claim generation | **Blocked** — dossier/report/export must not emit positive structure/function claims for that ingredient from v2 path |
| `canonical_v1` | **Unchanged** — veto applies **only** to v2 fields and v2-gated export guards |

**`unsafe_therapeutic_claim` (distinct from prohibited):**

| Action | Behaviour |
|--------|-----------|
| Ingredient numeric | Cap **`evidence_score_v2 ≤ 25.0`** |
| `claim_blocked` | **`false`** but `claim_review_required=true` |
| Customer-facing claims | Allowed only with **manual compliance review** flag; auto-generated marketing copy **suppressed** |

**Hierarchy when both present:** `prohibited_claim` wins → score `0`, `claim_blocked=true`.

**Recommended safest option:** **`prohibited_claim` → v2 score 0 + `claim_blocked=true` + block v2-gated claim generation.** Therapeutic-risk uses cap 25 + review flag, not full block of all copy (screening still visible).

---

### P8B-AUD-004 — Missing explicit `total_score` equality test when v2 disabled

**Problem:** Proposal §9 lists high-level tests but not byte-identical regression against a frozen baseline when v2 is disabled.

**Resolution — required future regression tests (normative checklist)**

Implement in a **future implementation phase** (not Phase 9). All tests run with **default config** (no v2 env vars in CI; v2 code paths compiled but unreachable).

#### A. `total_score` byte-for-byte equality

| Test ID | Name | Assertion |
|---------|------|-----------|
| REG-V2-001 | `test_total_score_unchanged_v2_disabled` | For frozen fixture run_ids (Phase 1 + Phase 2 mock pipelines), every ingredient `total_score` equals golden JSON **exactly** (two decimal places as returned today: `round(..., 2)`). |
| REG-V2-002 | `test_dimension_scores_unchanged_v2_disabled` | All seven `dimension_scores` keys match golden per ingredient. |
| REG-V2-003 | `test_weights_used_unchanged_v2_disabled` | `weights_used` == `CANONICAL_WEIGHTS`; `scoring_rubric_version` == `"canonical_v1"`. |

**Golden baseline method:** Capture once from signed-off commit before v2 merge; store under `backend/tests/fixtures/golden/canonical_v1_ranked/`. Any intentional rubric change requires new sign-off and golden refresh PR.

#### B. Ranking order unchanged

| Test ID | Name | Assertion |
|---------|------|-----------|
| REG-V2-010 | `test_ranking_order_unchanged_v2_disabled` | `ranked_ingredients[].ingredient_id` order identical to golden for each fixture run. |
| REG-V2-011 | `test_composite_score_sort_stable_v2_disabled` | Sort key `composite_score` descending ties broken identically to golden (document tie-break: stable sort by `ingredient_id` if needed). |

#### C. Shadow field absence / ignorance

| Test ID | Name | Assertion |
|---------|------|-----------|
| REG-V2-020 | `test_evidence_score_v2_shadow_absent_when_disabled` | Ranked/run API responses **omit** `evidence_score_v2*` keys OR (if optional null placeholders added) values are `null` and **ignored** by rank sort. |
| REG-V2-021 | `test_rank_endpoint_ignores_v2_when_disabled` | Even if DB contains shadow fields from manual test DB, rank sort uses `composite_score` from v1 only when `EVIDENCE_SCORING_MODE=disabled`. |

#### D. API backward compatibility

| Test ID | Name | Assertion |
|---------|------|-----------|
| REG-V2-030 | `test_ranked_api_schema_backward_compatible` | Default client parsing `ranked_ingredients[]` with v1 fields only does not fail; no required new fields. |
| REG-V2-031 | `test_openapi_optional_v2_fields` | New v2 fields documented as **optional**; absent in default CI responses. |
| REG-V2-032 | `test_phase2_pipeline_regression_v2_disabled` | Full Phase 2 mock pipeline completes; dossiers/formulas/report unchanged vs golden checksums where applicable. |

**Recommended safest option:** **Byte-for-byte `total_score` + ordered `ingredient_id` list + absent/ignored v2 fields** in default CI.

---

### P8B-AUD-005 — Strong-human band reachable from title heuristics alone

**Problem:** Phase 6 heuristic classification from titles/abstracts could label a single mock or weak source as RCT/human and reach “Strong human evidence” (75–100).

**Resolution — minimum requirements for “strong human evidence” band**

Band label **`strong_human_evidence`** may be assigned **only if all** gates pass:

| Gate ID | Requirement |
|---------|-------------|
| SH-01 | **≥ 2 independent non-mock sources** in `A_real` with distinct `source_id` and distinct `source_type` or distinct `pmid`/`nct_id` when present |
| SH-02 | **≥ 1** of those sources has `evidence_level` ∈ `{randomized_controlled_trial, systematic_review_or_meta_analysis}` |
| SH-03 | RCT/meta source has **usable abstract**: `no_abstract` flag **absent**; `metadata_only` flag **absent** on that source |
| SH-04 | **No** source in `A_real` with `claim_safety_level` ∈ `{prohibited_claim, unsafe_therapeutic_claim, metadata_only, mock_demo}` |
| SH-05 | **No** `registry_record` or `unknown_or_metadata_only` level used to satisfy SH-02 (registry cannot satisfy strong gate) |
| SH-06 | Ingredient-level: `conflicting_evidence_possible` flag **absent** on any assessment for ingredient |
| SH-07 | `human_relevance` ∉ `{registry_only}` for all sources counted toward SH-01/SH-02 |
| SH-08 | Fasting relevance: **≥ 1** source with `fasting_relevance` ∈ `{moderate, high}` **or** grounded observation `observation_type=fasting_relevance` linked to non-mock sources |
| SH-09 | **Title-only uplift forbidden:** `study_type` inferred solely from title keywords without abstract body **cannot** satisfy SH-02 unless `confidence_score ≥ 0.50` **and** abstract length ≥ 80 characters (non-mock) |

**If any gate fails:** Maximum band **`moderate_human_evidence`** (55–74) regardless of computed `S_raw`, unless a lower cap applies (metadata, prohibited, etc.).

**Recommended safest option:** **Conservative multi-source gating (SH-01–SH-09)** with registry and title-only RCT excluded from strong band.

---

## Recommended safest decision summary

| ID | Safest decision |
|----|-----------------|
| P8B-AUD-001 | `null` numeric + `mock_demo_not_scored` band + explicit UI copy |
| P8B-AUD-002 | Mock-only in `A_mock`; never top-k; audit-only per-source numbers |
| P8B-AUD-003 | `prohibited_claim` → v2=0, `claim_blocked=true`, block v2-gated claims |
| P8B-AUD-004 | Golden-file byte equality for `total_score` and rank order when disabled |
| P8B-AUD-005 | Strong band requires ≥2 independent non-mock human sources + real RCT/meta with abstract |

---

## Updated future implementation gate

Before merging any `evidence_score_v2` implementation PR:

1. **Phase 9 P1 resolution signed off** (this document).
2. **All REG-V2-* and proposal §9 tests** implemented and passing.
3. **Config defaults:** `EVIDENCE_SCORING_MODE=disabled`, `SCORING_RUBRIC_VERSION=canonical_v1` (no new runtime env vars in CI until explicit opt-in test job).
4. **Shadow-first:** First release computes `evidence_score_v2_shadow` only; **no** change to `total_score` or rank.
5. **Golden baselines** captured and reviewed in PR.
6. **UI/UX warnings** implemented per section below before shadow visible to users.
7. **Workshop resolution** for remaining P2 items (P8B-AUD-008–010) or documented waivers.
8. **Separate sign-off** for `evidence_adjusted_experimental` and any ranking change.

**Explicit prohibitions until later sign-off:**

- No change to `canonical_v1` weights or `compute_total_score`.
- No default ranking switch.
- No LLM in scoring path.
- No live retrieval in v2 unit tests.

---

## Updated future test checklist

Consolidated from proposal §9 + P1 resolutions:

### Scoring behaviour

- [ ] P8B-AUD-001: mock-only → `evidence_score_v2 is null`, band `mock_demo_not_scored`
- [ ] P8B-AUD-002: mock never in top-k; mock-only audit fields in breakdown
- [ ] P8B-AUD-003: prohibited → 0 + `claim_blocked`; unsafe_therapeutic → cap 25
- [ ] P8B-AUD-005: single heuristic RCT cannot reach strong band
- [ ] SR-01–SR-10 from proposal §5
- [ ] REG-V2-001 through REG-V2-032

### Integration / regression

- [ ] Phase 1 six-agent pipeline golden unchanged (v2 disabled)
- [ ] Phase 2 eight-agent pipeline golden unchanged (v2 disabled)
- [ ] Phase 5/6 assessments unchanged when v2 disabled
- [ ] Existing `test_scoring.py` unchanged behaviour

### Frontend (future)

- [ ] Mock-only v2 column shows “not scored”, not a number
- [ ] Shadow mode banner: “Experimental — not used for ranking”
- [ ] `claim_blocked` surfaces compliance warning
- [ ] No v2 label without `evidence_scoring_version` string

### Export / claims safety (P2 forward)

- [ ] P8B-AUD-008: API/export guard when `claim_blocked=true`

---

## Updated future UI/UX warning requirements

| Surface | Requirement |
|---------|-------------|
| Global | Persistent **[MOCK/DEMO OUTPUT]** banner (existing Phase 7/8 pattern) |
| Evidence page | “Evidence quality is **not** used for ranking” when v2 disabled (current) |
| v2 shadow column | Label: **“Evidence (v2 preview — experimental)”**; subtext: **“Not used for total score or rank”** |
| Mock-only ingredient | Show **“Mock/demo only — not scored”** instead of numeric v2 |
| `mock_demo_not_scored` band | Amber info callout, not success/green styling |
| `unsafe_prohibited_claim` band | Red compliance callout; **“Claims blocked — prohibited wording detected”** |
| `claim_review_required` | Amber; link to assessment `source_ids` |
| Ranked page | `total_score` tooltip: **“canonical_v1 agent rubric”**; never imply v2 drives rank unless experimental flag + banner |
| Delta display | Hide v1↔v2 delta when v2 is `null` |
| Dossier/report (experimental) | Watermark **“Draft — evidence v2 experimental — not for regulatory submission”** |

---

## Explicit baseline statements

| Item | Status |
|------|--------|
| `evidence_score_v2` | **Not implemented** |
| `canonical_v1` | **Active** — sole input to `total_score` and ranking |
| `total_score` | **Unchanged** |
| Ranking | **Unchanged** |
| Evidence quality → scoring | **Not wired** |
| Backend code (this phase) | **No changes** |
| Frontend code (this phase) | **No changes** |
| Migrations | **None** |
| Runtime env vars for v2 | **None added** |
| Real LLM / scraping / pilot loop | **Not added** |
| Future implementation | **Disabled by default · shadow-first** |

---

## Document control

| Field | Value |
|-------|--------|
| Phase | 9 (planning only) |
| Implements code | **No** |
| Supersedes proposal sections | §7.2 mock aggregation, §6 strong band, §9 REG tests (extends) |
| Next phase | Implementation (not started) — requires new sign-off |

---

*P1 resolution artifact only. Production behaviour remains `canonical_v1`.*
