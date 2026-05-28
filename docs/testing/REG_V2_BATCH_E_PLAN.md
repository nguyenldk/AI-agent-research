# REG-V2 Batch E — Runtime Export Guard Enforcement Tests (Phase 15 Plan)

**Status:** **Implemented in Phase 15** · REG-V2-065–088 in `backend/tests/test_reg_v2_batch_e.py`  
**Prerequisite:** Phase 14 signed off · REG-V2 Batch A + B + C + D green  
**Implementation module (future):** `backend/tests/test_reg_v2_batch_e.py`  
**Design:** [EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md](../design/EXPORT_CLAIM_GUARD_RUNTIME_ENFORCEMENT_PLAN.md) · [PHASE_15_PLANNING.md](../build/PHASE_15_PLANNING.md)

---

## Purpose

Prove that **runtime** export/claim guard enforcement:

- Defaults **off** and preserves existing HTTP responses
- When enabled, validates export-like routes via `validate_customer_facing_artifact()` / `guard_export_claims()`
- Returns **visible** 422 failures for blocked/review content
- Does **not** alter `canonical_v1`, ranking, `/ranked`, preview, or persisted artefacts
- Does **not** invoke LLM, retrieval, scraping, pilot, or vector DB

Batch D proves the **pure module**; Batch E proves **route wiring**.

---

## Test environment

| Setting | Default CI (most tests) | Batch E enabled job |
|---------|-------------------------|---------------------|
| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` | `true` (enforcement tests only) |
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | `true` for REG-V2-070, 077 |
| `AGENT_MODE` | `mock` | `mock` |
| `RETRIEVAL_MODE` | `mock` | `mock` |
| Golden fixtures | Unchanged | Unchanged |

### Fixtures (proposed)

| Fixture | Role |
|---------|------|
| `guard_off_client` | `enable_export_claim_guards=False` — backward compat |
| `guard_on_client` | `enable_export_claim_guards=True` — enforcement tests |
| `phase2_run_id` | Completed Phase 2 mock run (reuse Batch C pattern) |
| `unsafe_report_fixture` | Markdown with prohibited phrase injected via patch or test DB row |
| `safe_report_fixture` | Default mock report that passes guard |

Patch `get_settings` in: `config`, `phase2`, `export_guard_enforcement` (if separate), same pattern as Batch C.

---

## Required test map

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-065** | `test_reg_v2_065_export_claim_guards_default_false` | `Settings.enable_export_claim_guards` is `False` by default; `.env.example` documents false |
| **REG-V2-066** | `test_reg_v2_066_routes_unchanged_when_guards_disabled` | With flag false: report/dossier/formula status, body hash or golden snapshot match pre-enforcement baseline |
| **REG-V2-067** | `test_reg_v2_067_report_route_calls_validate_when_enabled` | Flag true: `GET .../report` triggers `validate_customer_facing_artifact` (wrap/spy) |
| **REG-V2-068** | `test_reg_v2_068_prohibited_claim_in_report_returns_422` | Injected prohibited text → 422, `export_guard_blocked=true`, violations non-empty |
| **REG-V2-069** | `test_reg_v2_069_unsafe_therapeutic_returns_review_not_approved` | Unsafe therapeutic → 422, `export_guard_review_required=true`, `customer_facing_allowed=false`, no approved flag |
| **REG-V2-070** | `test_reg_v2_070_v2_leakage_in_guarded_export_blocked` | Body containing `evidence_score_v2` substantiation → 422 when guards on |
| **REG-V2-071** | `test_reg_v2_071_mock_demo_as_proof_blocked` | Mock cited as proof in report → 422 |
| **REG-V2-072** | `test_reg_v2_072_registry_metadata_as_proof_blocked` | Registry-as-proof phrasing → 422 |
| **REG-V2-073** | `test_reg_v2_073_ranked_unchanged_guard_metadata_absent` | `GET .../ranked` with guards on: `assert_no_v2_fields`; no `export_guard_*` keys |
| **REG-V2-074** | `test_reg_v2_074_canonical_v1_unchanged_guards_enabled` | Golden phase2 `total_score` map unchanged after guarded export calls |
| **REG-V2-075** | `test_reg_v2_075_ranking_order_unchanged_guards_enabled` | Rank order equals golden after report 422/200 cycles |
| **REG-V2-076** | `test_reg_v2_076_guard_failures_do_not_mutate_persisted` | `IngredientScore` / `ResearchReport` rows unchanged after 422 |
| **REG-V2-077** | `test_reg_v2_077_preview_unaffected_by_export_guard_flag` | Preview 404/200 behaviour same with guards on vs off |
| **REG-V2-078** | `test_reg_v2_078_enforcement_no_llm_retrieval_scraping` | No `urlopen`, no LLM imports in enforcement module path |
| **REG-V2-079** | `test_reg_v2_079_missing_australian_disclaimer_triggers_block_or_review` | Report stripped of disclaimer strings → 422 when `require_australian_disclaimer=True` |
| **REG-V2-080** | `test_reg_v2_080_guard_mode_deterministic_with_fixtures` | Same artefact → same 422 body; repeat call identical |

---

## Optional tests (recommended)

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-081** | `test_reg_v2_081_disabled_mode_exact_422_schema_absent` | Flag false: report never returns `export_guard_violations` |
| **REG-V2-082** | `test_reg_v2_082_dossier_route_guarded_when_enabled` | Dossier markdown path calls validator; prohibited → 422 |
| **REG-V2-083** | `test_reg_v2_083_formula_route_guarded_when_enabled` | Formula JSON with disease claim in `suggested_claims` → 422 |
| **REG-V2-084** | `test_reg_v2_084_dossier_list_route_not_guarded` | `GET .../dossiers` unchanged when guards on |
| **REG-V2-085** | `test_reg_v2_085_pass_headers_present_when_enabled` | Safe report → 200 + `X-Export-Guard-Passed: true` (if headers adopted) |
| **REG-V2-086** | `test_reg_v2_086_no_v2_persistence_from_guard_route` | After guard calls, DB has no v2 columns/fields |
| **REG-V2-087** | `test_reg_v2_087_high_v2_score_does_not_approve_export` | Artifact with high v2 in leakage context still blocked; `externally_approved` not in response |
| **REG-V2-088** | `test_reg_v2_088_safe_mock_report_passes_when_enabled` | Default phase2 mock report returns 200 with guards on |

---

## Frontend tests (future, optional)

| Test ID | Scope |
|---------|--------|
| **REG-V2-UI-E01** | Report page displays 422 guard summary |
| **REG-V2-UI-E02** | No “export approved” from v2 preview |

Not required for Phase 15 backend sign-off.

---

## Implementation order (Batch E)

| Order | Tests | Gate |
|-------|-------|------|
| 1 | REG-V2-065, 066, 081 | Default off + backward compat |
| 2 | REG-V2-067, 080 | Wiring + determinism |
| 3 | REG-V2-068, 069, 079 | Claim + disclaimer failures |
| 4 | REG-V2-070, 071, 072, 087 | Evidence-source restrictions |
| 5 | REG-V2-082, 083, 084, 088 | Per-route coverage |
| 6 | REG-V2-073, 074, 075, 076, 077 | Ranking/preview/DB isolation |
| 7 | REG-V2-078 | No external deps |

Re-run **Batch A, B, C, D** on every Phase 15 PR.

---

## Relationship to Batch D

| Batch D | Batch E |
|---------|---------|
| Unit tests on pure `export_claim_guard` | HTTP route tests with flag on/off |
| May enable preview in isolation | Proves preview + guard flags independent |
| REG-V2-039–054 on module | REG-V2-065–080 on routes |

---

## Sign-off requirement

Phase 15 implementation sign-off requires **REG-V2-065 through REG-V2-080** green (081–088 recommended). Batches A–D must be re-run and pass.

---

*Planning only — no tests implemented in this phase.*
