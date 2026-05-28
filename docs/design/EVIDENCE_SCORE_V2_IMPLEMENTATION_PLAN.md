# Evidence Score V2 — Implementation Plan

**Version:** 1.0 (implementation readiness)  
**Status:** Planning only · **Not implemented**  
**Normative behaviour:** [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](EVIDENCE_SCORING_V2_P1_RESOLUTION.md)  
**Parent design:** [EVIDENCE_SCORING_V2_PROPOSAL.md](EVIDENCE_SCORING_V2_PROPOSAL.md) (historical; §7.2 superseded)  
**Golden tests:** [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md)  
**Phase summary:** [PHASE_10_PLANNING.md](../build/PHASE_10_PLANNING.md)

---

## Executive summary

This document is the **single implementation-readiness spec** future engineers must follow. It supersedes unsafe draft aggregation in proposal §7.2, specifies export guards, golden baselines, test order, API/UI contracts, storage, and phased PR strategy.

| Statement | Value |
|-----------|--------|
| `evidence_score_v2` | **Not implemented** |
| `canonical_v1` | **Active** for `total_score` and ranking |
| First code phase | **Phase 11** (golden tests only) |
| First scoring code | **Phase 12** (module disabled by default) |

---

## 1. Superseded formula cleanup (P9-AUD-001)

### 1.1 Superseded logic (DO NOT IMPLEMENT)

The following appeared in [EVIDENCE_SCORING_V2_PROPOSAL.md §7.2](EVIDENCE_SCORING_V2_PROPOSAL.md#72-ingredient-level-aggregation) and is **withdrawn**:

```text
# SUPERSEDED — UNSAFE — DO NOT USE
S_mock = min(0.14, max(source_contribution(a) for a in A_mock) if A_mock else 0)
S_raw = max(S_mock, S_real × O)
evidence_score_v2 = round(100 × S_capped, 1)   # when |A_real| == 0 this yields positive mock score
```

**Why superseded:**

| Defect | Consequence |
|--------|-------------|
| `max(S_mock, S_real × O)` | Mock-only runs produce numeric v2 up to 14 — misleading (P8B-AUD-001) |
| Positive score when `\|A_real\| == 0` | Users compare mock “evidence strength” to `canonical_v1` |
| `S_mock` in `S_raw` | Violates MP-02/MP-03 (mock must not set ingredient numeric) |

### 1.2 Normative aggregation (implement in Phase 12)

Replace §7.2 with this algorithm. Per-source `source_contribution` from proposal §7.1 remains valid **except** mock pool rules below.

```text
# Pool split (MP-01–MP-06)
A_mock = assessments where is_mock OR evidence_level=mock_demo OR claim_safety_level=mock_demo
A_real = all other assessments for ingredient (defence: exclude EvidenceSourceSummary.is_mock)

# Non-mock aggregation (top-k k=3, weights [1.0, 0.6, 0.35])
if |A_real| == 0:
  evidence_score_v2 = null
  evidence_score_v2_band = "mock_demo_not_scored"
  evidence_score_v2_display = "Mock/demo only — not scored"
  # Optional audit-only in breakdown:
  S_mock_audit = min(0.14, max(source_contribution(a) for a in A_mock)) if A_mock else null
  STOP ingredient scoring (no numeric v2)

# Ingredient veto: prohibited_claim (assessment OR observation)
if any prohibited_claim on ingredient:
  evidence_score_v2 = 0.0
  evidence_score_v2_band = "unsafe_prohibited_claim"
  claim_blocked = true
  claim_block_reason = "prohibited_claim_detected"
  STOP (block v2-gated claims — Phase 14)

else:
  contributions = sorted([source_contribution(a) for a in A_real], reverse=True)[:3]
  weights = [1.0, 0.6, 0.35][:len(contributions)]
  S_real = weighted_mean(contributions, weights)   # 0 if empty handled above

  O = observation_consistency_factor(observations, A_real)   # 0.85–1.0
  S_raw = S_real × O   # NO max(S_mock, ...)

  S_capped = apply_band_caps(S_raw, A_real, observations)

  # unsafe_therapeutic_claim ingredient cap
  if any unsafe_therapeutic_claim on ingredient:
    S_capped = min(S_capped, 0.25)
    claim_review_required = true

  # Strong band gates SH-01–SH-09 (band label, may cap below computed)
  evidence_score_v2_band = assign_band(S_capped, gates SH-01..SH-09)
  evidence_score_v2 = round(100 × min(S_capped, band_ceiling(evidence_score_v2_band)), 1)
```

**Checklist for implementers:**

- [ ] Mock-only → `evidence_score_v2 = null`, band `mock_demo_not_scored`  
- [ ] Mock never in `A_real` or top-k  
- [ ] `prohibited_claim` → score `0`, `claim_blocked=true`  
- [ ] `unsafe_therapeutic_claim` → cap ≤ 25, `claim_review_required=true`  
- [ ] Strong band only if SH-01–SH-09 all pass  

---

## 2. Golden baseline plan (P9-AUD-004)

Full specification: [REG_V2_GOLDEN_BASELINE_PLAN.md](../testing/REG_V2_GOLDEN_BASELINE_PLAN.md).

**Phase 11 deliverables:**

- `backend/tests/fixtures/golden/canonical_v1_ranked/`  
- `tests/test_reg_v2_canonical_baseline.py` implementing REG-V2-001–003, 010–011, 030–032  
- Capture script + `_capture_manifest.json`  

**Gate:** Phase 12 PR blocked until Batch A tests green on `main`.

---

## 3. REG-V2 test implementation order

### 3.1 Batch A — Phase 11 (before any v2 code)

| Order | Test ID | Must pass before |
|-------|---------|------------------|
| 1 | REG-V2-003 | Any PR touching scoring |
| 2 | REG-V2-001, 002 | Phase 12 |
| 3 | REG-V2-010, 011 | Phase 12 |
| 4 | REG-V2-030, 031 | Phase 12 |
| 5 | REG-V2-032 | Phase 12 |

### 3.2 Batch B — Phase 12 (v2 module, still disabled in prod)

| Order | Tests | Must pass before |
|-------|-------|------------------|
| 1 | `test_mock_only_returns_null_v2_score` | Merge v2 module |
| 2 | `test_mock_never_in_real_pool` | Merge v2 module |
| 3 | SR-01–SR-10 (proposal §5) | Merge v2 module |
| 4 | `test_prohibited_claim_sets_claim_blocked` | Merge v2 module |
| 5 | `test_unsafe_therapeutic_caps_at_25` | Merge v2 module |
| 6 | `test_strong_band_requires_sh_gates` | Merge v2 module |
| 7 | `test_metadata_only_cannot_exceed_35` | Merge v2 module |
| 8 | `test_no_live_retrieval_in_v2_tests` | Merge v2 module |

Re-run **entire Batch A** on every Phase 12 commit.

### 3.3 Batch C — Phase 13 (shadow API/UI)

| Order | Tests | Must pass before |
|-------|-------|------------------|
| 1 | REG-V2-020, 021 | Exposing shadow fields on `/ranked` or evidence endpoints |
| 2 | Frontend: shadow banner, null mock-only display | Dashboard shadow column |
| 3 | `test_shadow_fields_optional_in_openapi` | API release |

### 3.4 Batch D — Phase 14 (export/claim)

| Order | Tests | Must pass before |
|-------|-------|------------------|
| 1 | EXP-V2-001–008 (§4) | Any export using v2 flags |
| 2 | Re-run Batches A–C | Phase 14 merge |

### 3.5 Post-shadow (Phase 15+)

- Experimental `total_score_experimental` — separate test module + sign-off  
- Ranking mode experimental — REG-V2-xxx extension, not in Phase 10–14 scope  

---

## 4. Export and claim guard test specification (P9-AUD-003)

Resolves P8B-AUD-008. **No export or customer claim generation may consume v2 until Batch D passes.**

### 4.1 Guard rules (normative)

| Guard ID | Condition | Export / claim behaviour |
|----------|-----------|------------------------|
| EG-01 | `claim_blocked == true` | Omit ingredient from positive marketing claims; insert compliance stub |
| EG-02 | `claim_block_reason == prohibited_claim_detected` | Report section shows **“Claims blocked — prohibited wording”** |
| EG-03 | `claim_review_required == true` | No auto-generated structure/function sentences; manual review placeholder only |
| EG-04 | `evidence_score_v2_band == mock_demo_not_scored` | Export must not cite v2 as evidence strength |
| EG-05 | `evidence_score_v2 == null` | No numeric v2 in PDF/Markdown export tables |
| EG-06 | `EVIDENCE_SCORING_MODE=disabled` | Export uses only `canonical_v1` / agent rubric text |
| EG-07 | Shadow mode | Watermark: **“Evidence v2 preview — not used for ranking or regulatory substantiation”** |
| EG-08 | Dossier `supporting_citation_ids` | Must not add citations solely because v2 score increased |

### 4.2 Required tests (EXP-V2-*)

| Test ID | Name | Assertion |
|---------|------|-----------|
| EXP-V2-001 | `test_export_omits_positive_claims_when_claim_blocked` | Mock dossier/report generator skips positive claims for ingredient |
| EXP-V2-002 | `test_export_includes_compliance_stub_prohibited` | Stub text present with `source_ids` |
| EXP-V2-003 | `test_export_no_auto_copy_claim_review_required` | No marketing sentences when `claim_review_required` |
| EXP-V2-004 | `test_export_no_numeric_v2_when_null` | Tables exclude v2 column or show “not scored” |
| EXP-V2-005 | `test_export_canonical_only_when_v2_disabled` | Snapshot matches pre-v2 golden `artifacts_sha256` |
| EXP-V2-006 | `test_api_report_endpoint_respects_claim_blocked` | `GET .../report` content check |
| EXP-V2-007 | `test_dossier_no_v2_only_citations` | Citation list unchanged vs v1 when shadow on |
| EXP-V2-008 | `test_export_watermark_shadow_mode` | Shadow watermark string present when mode=shadow |

**Phase 14 only** — do not implement claim generation expansion in Phase 10–13.

---

## 5. Score distribution and observation override (P9-AUD-005)

Workshop decisions for Phase 12 implementers (planning resolution — not code).

### 5.1 `formulation_context_missing` (P8B-AUD-009)

| Decision | Detail |
|----------|--------|
| Treatment | Universal flag applies **×0.95** to `U(a)` (uncertainty), not relevance |
| Expected distribution | Mock runs: majority of ingredients 35–65 v2 when real sources exist; mock-only: **null** |
| Band impact | Cannot alone promote to `strong_human_evidence` |
| Dashboard | Show flag in breakdown; no red banner unless combined with safety flags |

### 5.2 Observation-level prohibited override (P8B-AUD-010)

| Scenario | Rule |
|----------|------|
| Observation `claim_safety_level=prohibited_claim`, no assessment match | **Same as assessment** — ingredient veto EG-01/EG-02 |
| Observation prohibited, assessment `safe_structure_function` | **Assessment overridden** — prohibited wins; reclassify assessment in breakdown audit flag `observation_override_applied` |
| Observation `unsafe_therapeutic`, assessment safe | Cap 25 + `claim_review_required`; no full block unless prohibited |
| Multiple observations conflict | Worst wins: `prohibited_claim` > `unsafe_therapeutic` > `metadata_only` |

### 5.3 Moderate human band minimum sources

| Band | Minimum (planning default) |
|------|----------------------------|
| `moderate_human_evidence` | ≥1 non-mock human clinical+ OR ≥2 non-mock mechanistic/review with fasting relevance moderate+ |
| `strong_human_evidence` | SH-01–SH-09 (unchanged from Phase 9) |
| `metadata_only` | Registry/unknown only — max 34 |

### 5.4 Expected v2 distribution (mock Phase 2 run, planning estimates)

For product sanity checks after Phase 12 — **not pass/fail CI**:

| Band | Expected % of ingredients (mock) |
|------|-----------------------------------|
| `mock_demo_not_scored` | 30–50% (mock-only retrieval default) |
| `metadata_only` | 10–25% |
| `weak_indirect` | 15–30% |
| `moderate_human` | 5–15% |
| `strong_human` | **0%** (SH gates; mock titles should not pass) |
| `unsafe_prohibited_claim` | 0–5% (fixture-dependent) |

---

## 6. Future shadow-score API shape

**Default today:** no v2 fields. **Future:** optional block when `EVIDENCE_SCORING_MODE=shadow` (disabled in CI/production default).

### 6.1 Ranked endpoint extension (optional fields)

`GET /api/runs/{run_id}/ranked` — **unchanged required fields**. Ranking sort **always** `composite_score` from `canonical_v1` (`IngredientScore.total_score`).

```json
{
  "run_id": "uuid",
  "is_mock": true,
  "scoring_rubric_version": "canonical_v1",
  "weights_used": { "evidence": 0.25, "...": "..." },
  "evidence_scoring_mode": "disabled",
  "evidence_scoring_version": null,
  "ranked_ingredients": [
    {
      "ingredient_id": "caffeine",
      "rank": 1,
      "total_score": 78.45,
      "composite_score": 78.45,
      "recommendation": "include",
      "dimension_scores": { "...": "..." },
      "evidence_v2_preview": {
        "evidence_score_v2": 52.0,
        "evidence_score_v2_band": "moderate_human_evidence",
        "evidence_score_v2_display": null,
        "claim_blocked": false,
        "claim_review_required": false,
        "scoring_disclaimer": "Preview only — not used for total_score or ranking"
      }
    }
  ]
}
```

**Mock-only ingredient example:**

```json
"evidence_v2_preview": {
  "evidence_score_v2": null,
  "evidence_score_v2_band": "mock_demo_not_scored",
  "evidence_score_v2_display": "Mock/demo only — not scored",
  "claim_blocked": false,
  "claim_review_required": false,
  "scoring_disclaimer": "Preview only — not used for total_score or ranking"
}
```

### 6.2 Dedicated evidence scoring endpoint (alternative)

`GET /api/runs/{run_id}/evidence-scores/v2` — returns full breakdown JSON; ranked endpoint stays minimal. **Safer for backward compatibility** if adopted in Phase 13.

**Recommendation:** Use **nested optional `evidence_v2_preview`** on ranked + dedicated breakdown endpoint for audit UI.

### 6.3 Invariants

| Rule | Detail |
|------|--------|
| Rank sort | **Never** use `evidence_score_v2` |
| `total_score` | **Never** include v2 unless `EVIDENCE_SCORING_MODE=experimental` + separate field `total_score_experimental` |
| Default mode | `evidence_scoring_mode: "disabled"` — omit `evidence_v2_preview` entirely (REG-V2-020) |

---

## 7. Future UI copy (Phase 13)

Exact strings for implementers (English AU).

| Key / state | Headline | Body |
|-------------|----------|------|
| `mock_demo_not_scored` | Mock/demo only — not scored | This ingredient has demonstration sources only. Evidence v2 preview does not assign a numeric score. Ranking uses canonical_v1. |
| `evidence_score_v2_unavailable` | Evidence preview unavailable | v2 preview could not be computed for this run. Ranking is unchanged. |
| `evidence_score_v2_shadow_only` | Evidence (v2 preview — experimental) | Not used for total score or ranking. For internal screening only. Not FSANZ/TGA substantiation. |
| `claim_blocked` | Claims blocked | Prohibited wording detected in evidence screening. Do not use for customer-facing claims without legal review. |
| `claim_review_required` | Compliance review required | Therapeutic-risk wording detected. v2 score capped. Manual FSANZ/TGA review required before marketing copy. |
| `metadata_only_evidence` | Metadata only — screening | Registry or abstract-limited records do not prove efficacy. |
| `registry_only_evidence` | Registry record — not efficacy proof | Clinical trial registry entries support monitoring only, not confirmed outcomes. |
| Global banner (shadow) | [MOCK/DEMO OUTPUT] | Evidence v2 preview is experimental and does not affect ranking. |

**Accessibility:** Use `role="alert"` for `claim_blocked`; `role="status"` for informational bands.

---

## 8. Storage decision (planning only)

### Options

| Option | Description | Pros | Cons |
|--------|-------------|------|------|
| **A. On-demand** | Compute v2 at read time from persisted Phase 5–6 assessments | No migration; always matches latest formula version if version tagged | CPU per request; harder to audit historical formula version |
| **B. JSON on `IngredientScore`** | Add nullable `evidence_v2_preview JSON` column | Fast reads; snapshot per run | Migration; schema drift; must recompute on formula bump |
| **C. Separate table `ingredient_evidence_scores_v2`** | Normalized rows per run/ingredient | Clean audit; easy to drop | Migration; join complexity |

### Recommendation (safest)

**Phase 12–13:** **Option A (on-demand)** behind `EVIDENCE_SCORING_MODE=shadow` with in-memory memoization per request.

**Phase 13b (optional):** **Option C** persist shadow snapshot **after** run completes (async job), only when `shadow` mode enabled — immutable `formula_version` + `evidence_scoring_version` on row.

**Do not** overwrite `IngredientScore.total_score` or `dimension_scores`.

**Rationale:** Avoids migration before value proven; persisted shadow only when audit trail required and Batch A proves v1 unchanged.

---

## 9. Phase split recommendation

| Phase | PR focus | Code allowed | Sign-off |
|-------|----------|--------------|----------|
| **10** | Planning (this doc) | Docs only | Planning complete |
| **11** | Golden + REG-V2 Batch A | Tests + fixtures + capture script | Test green, golden reviewed |
| **12** | `app/scoring/evidence_v2.py` (pure functions) | Module + Batch B unit tests; feature flag default off | No API change |
| **13** | Shadow API + dashboard column | Optional fields; Batch C; UI copy §6 | Product + compliance review |
| **14** | Export/dossier guards | Batch D only | Compliance review |
| **15+** | `experimental` total, `canonical_v2_candidate` | Separate charter | Executive + regulatory |

**Max PR size:** Phase 12 ≤ ~800 LOC; split Batch B tests across 2 PRs if needed.

---

## 10. Remaining risks before implementation

| Risk | Severity | Mitigation |
|------|----------|------------|
| Implementer copies old §7.2 from proposal | **High** | Strikethrough in proposal; this doc §1 normative |
| Golden never captured | **High** | Phase 11 gate |
| Shadow field breaks clients | Medium | Optional nested object; REG-V2-030 |
| Heuristic Phase 6 misclassification | Medium | SH gates; strong band 0% expected on mock |
| Export leaks positive claims | **High** | Phase 14 Batch D before export use |
| Formula version drift | Medium | Tag `evidence_scoring_version` on every compute |
| Env flag left on in production | Medium | CI asserts disabled; startup log warning |
| Observation override missed | Medium | §5.2 rules + EXP-V2 tests |

---

## Document control

| Field | Value |
|-------|--------|
| Implements code | **No** |
| `canonical_v1` | **Unchanged** |
| `evidence_score_v2` | **Not implemented** |

---

*Implementation readiness plan only. Production behaviour remains `canonical_v1`.*
