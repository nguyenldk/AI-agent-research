# REG-V2 Batch C — Shadow Preview Tests (Phase 13)

**Status:** **Implemented in Phase 13** · **REG-V2-023–038 pass** in `backend/tests/test_reg_v2_batch_c.py`  
**Prerequisite:** Phase 12 signed off · REG-V2 Batch A + B green  
**Related:** [EVIDENCE_V2_SHADOW_API_UI_PLAN.md](../design/EVIDENCE_V2_SHADOW_API_UI_PLAN.md) · [PHASE_13_SIGNOFF.md](../build/PHASE_13_SIGNOFF.md)

> This document began as the Batch C **plan** and now records the **implemented** Batch C test scope and assertions.

---

## Purpose

Prove that shadow API/UI exposure of `evidence_score_v2`:

- Is **disabled by default**
- Does **not** alter `canonical_v1` golden outputs or ranked API shape
- Exposes preview **only** through the approved gated mechanism when enabled
- Does **not** persist, export, or rank using v2

---

## Test environment

| Setting | Default CI | Batch C enabled job |
|---------|------------|-------------------|
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | `true` (preview tests only) |
| `AGENT_MODE` | `mock` | `mock` |
| `RETRIEVAL_MODE` | `mock` | `mock` |
| Golden fixtures | Unchanged | Unchanged |

Use existing `golden_baseline_client` fixture from Batch A where pipeline assertions needed.

---

## Required test map

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-023** | `test_reg_v2_023_preview_disabled_by_default` | `ENABLE_EVIDENCE_V2_PREVIEW=false` → `GET .../evidence-v2-preview` returns **404** (or route not mounted) |
| **REG-V2-024** | `test_reg_v2_024_ranked_unchanged_when_preview_disabled` | Ranked response matches golden; `assert_no_v2_fields(ranked)` |
| **REG-V2-025** | `test_reg_v2_025_preview_only_via_shadow_endpoint_when_enabled` | Flag true → preview 200 from dedicated endpoint; ranked still has **no** v2 keys |
| **REG-V2-026** | `test_reg_v2_026_preview_does_not_change_total_score` | Phase 2 run `total_score` map equals golden before/after preview GET |
| **REG-V2-027** | `test_reg_v2_027_preview_does_not_change_ranking_order` | `ranked_ingredient_ids` equals golden before/after preview GET |
| **REG-V2-028** | `test_reg_v2_028_preview_does_not_persist_ingredient_scores` | DB `IngredientScore.total_score` unchanged after preview GET |
| **REG-V2-029** | `test_reg_v2_029_mock_only_preview_null_band` | Flag true + mock-only ingredient → `evidence_score_v2` null, `mock_demo_not_scored` |
| **REG-V2-030** | `test_reg_v2_030_ranked_backward_compat_separate_endpoint` | Client parsing ranked golden JSON unchanged; preview is separate fetch |
| **REG-V2-031** | `test_reg_v2_031_preview_response_includes_disclaimer` | JSON contains `scoring_disclaimer` with “does not affect” / “ranking” |
| **REG-V2-032** | `test_reg_v2_032_exports_formulas_dossiers_ignore_preview` | Report/dossier/formula endpoints unchanged; no v2 strings in markdown bodies |

---

## Additional tests (recommended)

| Test ID | Proposed test name | Assertion |
|---------|-------------------|-----------|
| **REG-V2-033** | `test_reg_v2_033_missing_evidence_agent_unavailable` | Run without scientific_evidence → preview `unavailable_reason`, no fabricated scores |
| **REG-V2-034** | `test_reg_v2_034_prohibited_claim_blocked_in_preview` | Preview ingredient shows `claim_blocked=true`, score 0 |
| **REG-V2-035** | `test_reg_v2_035_unsafe_therapeutic_review_in_preview` | `claim_review_required=true`, score ≤ 25 |
| **REG-V2-036** | `test_reg_v2_036_metadata_only_not_strong_in_preview` | Registry/metadata fixture band ≠ strong_human |
| **REG-V2-037** | `test_reg_v2_037_preview_no_live_retrieval` | Mock patch `urlopen` / retriever — preview handler does not call network |
| **REG-V2-038** | `test_reg_v2_038_preview_uses_compute_evidence_score_v2` | Spy/wrapper confirms module entry (no duplicate formula in route) |

---

## Frontend tests (implemented — Phase 13)

Covered in `frontend/tests/EvidenceV2Preview.test.tsx` (panel hidden when flag off, panel + disclaimer copy when on, ranked page has no v2 column).

| Test ID | Scope | Status |
|---------|--------|--------|
| **REG-V2-UI-01** | Panel not rendered when `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false` | ✅ Vitest |
| **REG-V2-UI-02** | Panel shows “does not affect ranking” / not customer-facing copy | ✅ Vitest |
| **REG-V2-UI-03** | Mock-only handling via API preview response | Partial (API-driven) |
| **REG-V2-UI-04** | Ranked page has no v2 numeric column | ✅ Vitest |

**Future (Phase 14 planning):** dual-flag integration test (P2-TEST-002); **REG-V2 Batch D** stronger export/claim guards beyond Batch C substring checks (P2-TEST-001).

---

## Implementation order (Batch C)

| Order | Tests | Gate |
|-------|-------|------|
| 1 | REG-V2-023, 024 | Preview route behind flag; ranked unchanged |
| 2 | REG-V2-025, 030, 031 | Enabled preview endpoint + disclaimers |
| 3 | REG-V2-026, 027, 028 | No side effects on canonical data |
| 4 | REG-V2-029, 033–036 | Safety behaviour via API |
| 5 | REG-V2-032, 037, 038 | Non-consumption + architecture |
| 6 | Re-run **entire** Batch A + B | Regression |

---

## CI layout (proposed)

```text
# Default job (always)
pytest -m "not integration"   # includes Batch A, B; Batch C tests skip or env false

# Optional job
ENABLE_EVIDENCE_V2_PREVIEW=1 pytest tests/test_reg_v2_batch_c.py -v
```

Batch C tests that need flag true must **not** break default job when flag is false.

---

## Golden file policy

- **Do not** update `phase1_ranked.json` / `phase2_ranked.json` for Phase 13 unless ranked API shape intentionally changes (it must not).
- Preview endpoint may have its own fixture snapshots under `tests/fixtures/golden/evidence_v2_preview/` (future, optional).

---

## Sign-off dependency

Phase 13 implementation sign-off requires **all** REG-V2-023–032 green, plus recommended 033–038, and Batch A + B still green.

---

*Planning only. No test code added in Phase 13 planning.*
