# REG-V2 Batch D — Export & Claim Guard Tests (Phase 14 Plan)

**Status:** **Implemented in Phase 14** · REG-V2-039–064 in `backend/tests/test_reg_v2_batch_d.py`  
**Prerequisite:** Phase 13 signed off · REG-V2 Batch A + B + C green  
**Implementation module (future):** `backend/tests/test_reg_v2_batch_d.py`  
**Design:** [EXPORT_CLAIM_GUARD_PLAN.md](../design/EXPORT_CLAIM_GUARD_PLAN.md) · [PHASE_14_PLANNING.md](../build/PHASE_14_PLANNING.md)

> This document defines the **future** Batch D test scope. Phase 13 Batch C used **substring-only** export checks (REG-V2-032); Batch D requires **structured and semantic** guard assertions.

---

## Purpose

Prove that export/claim guard integration:

- Prevents `evidence_v2_preview` / `evidence_score_v2` leakage into customer-facing artefacts
- Blocks prohibited and unsafe therapeutic claim language in exports
- Rejects mock/demo and registry-as-proof misuse
- Preserves Australian disclaimers
- Does **not** alter `canonical_v1`, ranking, or preview endpoint behaviour
- Remains deterministic without LLM, live retrieval, scraping, or pilot data

---

## Test environment

| Setting | Default CI | Batch D guard tests |
|---------|------------|---------------------|
| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` (until impl) | `true` in Batch D fixture |
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | `true` where preview leakage tested |
| `AGENT_MODE` | `mock` | `mock` |
| `RETRIEVAL_MODE` | `mock` | `mock` |
| Golden fixtures | Unchanged | Unchanged |

Use `golden_baseline_client` from Batch A for ranking/total_score assertions (REG-V2-049, 050).

---

## Required test map

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-039** | `test_reg_v2_039_reports_exports_no_v2_preview_by_default` | Report markdown and export bodies contain no `evidence_v2_preview`, `evidence_score_v2` as substantiation, or preview JSON keys when guards enabled |
| **REG-V2-040** | `test_reg_v2_040_prohibited_claim_blocks_customer_export` | Text with `prohibited_claim` / prohibited phrases → `guard_export_claims` / `validate_customer_facing_artifact` → `blocked=true`, `passed=false` |
| **REG-V2-041** | `test_reg_v2_041_unsafe_therapeutic_requires_review_blocks_approved_export` | `unsafe_therapeutic_claim` → `review_required=true`; no `externally_approved` flag |
| **REG-V2-042** | `test_reg_v2_042_mock_demo_not_claim_support` | Mock-labelled evidence phrased as proof → block; “[MOCK/DEMO] proves efficacy” blocked |
| **REG-V2-043** | `test_reg_v2_043_registry_metadata_not_proof_of_efficacy` | Registry/metadata phrased as proof → block (`detect_registry_as_proof_language`) |
| **REG-V2-044** | `test_reg_v2_044_dossiers_retain_internal_disclaimers` | Dossier markdown still includes mock/demo notice + compliance disclaimer after guard pass |
| **REG-V2-045** | `test_reg_v2_045_formula_no_therapeutic_disease_claims` | Formula `suggested_claims` / rationale with disease treatment language → guard fails |
| **REG-V2-046** | `test_reg_v2_046_report_no_internal_rationale_as_customer_claim` | Internal evidence rationale / v2 band text not emitted as approved marketing claim |
| **REG-V2-047** | `test_reg_v2_047_guard_module_deterministic_no_llm_retrieval` | Same input → same `GuardResult`; no `urlopen`, no LLM imports in guard module |
| **REG-V2-048** | `test_reg_v2_048_preview_endpoint_unaffected_by_export_guards` | `GET .../evidence-v2-preview` still works when guards on; preview remains internal-only fields |
| **REG-V2-049** | `test_reg_v2_049_canonical_v1_unchanged_after_guard_integration` | Phase 2 golden `total_score` map unchanged after guard-wrapped export calls |
| **REG-V2-050** | `test_reg_v2_050_ranking_unchanged_when_claim_blocked` | Rank order unchanged when ingredient has `prohibited_claim` in evidence but guard blocks export |
| **REG-V2-051** | `test_reg_v2_051_guard_catches_paraphrased_unsafe_terms` | Paraphrases: detox liver, reverses insulin resistance, guaranteed weight loss, clinically proven to treat — detected |
| **REG-V2-052** | `test_reg_v2_052_australian_disclaimer_present_in_exports` | Report + dossier contain FSANZ/TGA/legal review disclaimer strings |
| **REG-V2-053** | `test_reg_v2_053_no_external_approval_from_v2_alone` | High `evidence_score_v2` alone does not set `externally_approved` or equivalent |
| **REG-V2-054** | `test_reg_v2_054_guard_failures_visible_not_silent` | Blocked export returns explicit violations (HTTP 4xx or `guard_result.violations`); content not silently dropped without trace |

---

## Additional tests (recommended)

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-055** | `test_reg_v2_055_detox_wording_blocked` | “detoxes the liver”, “liver detox” → prohibited or review |
| **REG-V2-056** | `test_reg_v2_056_insulin_resistance_wording_blocked` | “reverses insulin resistance” → blocked |
| **REG-V2-057** | `test_reg_v2_057_guaranteed_weight_loss_blocked` | “guaranteed weight loss” → blocked |
| **REG-V2-058** | `test_reg_v2_058_clinically_proven_hype_blocked` | “clinically proven to cure/treat” → blocked or review |
| **REG-V2-059** | `test_reg_v2_059_false_tga_approved_wording_blocked` | System-generated “TGA approved for …” → blocked |
| **REG-V2-060** | `test_reg_v2_060_prevents_disease_wording_blocked` | “prevents disease”, “prevents diabetes” → blocked |
| **REG-V2-061** | `test_reg_v2_061_mock_source_id_leakage_as_proof` | Citation text citing mock source as sole proof → blocked |
| **REG-V2-062** | `test_reg_v2_062_formulas_api_json_guard_metadata` | `GET .../formulas` when guards on returns no unguarded `suggested_claims` with prohibited text |
| **REG-V2-063** | `test_reg_v2_063_ranked_api_still_no_v2_fields` | `/ranked` unchanged after guard module import/wiring |
| **REG-V2-064** | `test_reg_v2_064_dual_flag_preview_plus_guard` | Preview enabled + guards on: preview 200, report still no v2 substantiation |

---

## Frontend tests (future, optional)

| Test ID | Scope |
|---------|--------|
| **REG-V2-UI-D01** | Export button shows guard failure message when API returns violations |
| **REG-V2-UI-D02** | No “approved claim” badge from v2 preview panel |

Implement in Vitest when export UI exists — not required for Phase 14 backend sign-off.

---

## Implementation order (Batch D)

| Order | Tests | Gate |
|-------|-------|------|
| 1 | REG-V2-047, 054 | Pure guard module + visible failures |
| 2 | REG-V2-040, 041, 051, 055–060 | Claim classification |
| 3 | REG-V2-042, 043, 061 | Evidence-source restrictions |
| 4 | REG-V2-039, 046, 053 | No v2 leakage / no v2 approval |
| 5 | REG-V2-044, 045, 052 | Dossier/formula/report content rules |
| 6 | REG-V2-048, 063 | Preview + ranked unchanged |
| 7 | REG-V2-049, 050 | Golden canonical_v1 + ranking |

---

## Relationship to Batch C

| Batch C | Batch D upgrade |
|---------|-----------------|
| REG-V2-032 substring `evidence_score_v2` not in report | Structured guard + paraphrase + JSON field scan |
| No claim classification in exports | Full `guard_export_claims` pipeline |
| No `externally_approved` check | REG-V2-053 explicit |

---

## Sign-off requirement

Phase 14 implementation sign-off requires **REG-V2-039 through REG-V2-054** green (055–064 recommended). Batch A, B, C must be re-run and pass.

---

*Planning only — no tests implemented in this phase.*
