# Phase 11 — Canonical V1 Golden Baselines (REG-V2 Batch A)

## Status

**Implemented · Safety gate before Phase 12 module**

| Item | Status (at Phase 11 close) | Status (after Phase 12) |
|------|---------------------------|-------------------------|
| Golden fixtures | **Captured** | Unchanged |
| REG-V2 Batch A tests | **Implemented** | Still required |
| `evidence_score_v2` in production | **Not implemented** | **Calculation module exists** — disabled by default; **not wired** to ranking/API/UI/DB |
| `canonical_v1` | **Active** (unchanged) | **Still active** for product behaviour |
| Scoring / ranking / API behaviour | **Unchanged** (regression-locked) | Unchanged |

## Objective

Freeze **`canonical_v1`** ranked outputs and prove via CI that mock pipelines and ranked API responses remain stable before any v2 scoring code is added.

## Golden fixture files

| File | Source |
|------|--------|
| `backend/tests/fixtures/golden/canonical_v1_ranked/phase1_ranked.json` | Ranking agent output after `POST /api/runs` |
| `backend/tests/fixtures/golden/canonical_v1_ranked/phase2_ranked.json` | `GET /api/runs/{id}/ranked` after `POST /api/runs/phase2` |
| `backend/tests/fixtures/golden/canonical_v1_ranked/_capture_manifest.json` | Capture metadata |

**Capture environment:** `AGENT_MODE=mock`, `RETRIEVAL_MODE=mock`, full `docs/data/seed_ingredients.csv` (24 seeds), `scoring_rubric_version=canonical_v1`.

**Ranked count:** 12 ingredients per fixture (shortlist cap).

## Re-capture procedure

From `backend/`:

```bash
python scripts/capture_canonical_v1_golden.py
pytest tests/test_reg_v2_batch_a.py -v
```

Re-capture only after intentional `canonical_v1` rubric change with sign-off. Update golden files in the same PR as the rubric change.

**Intentional dependency:** Golden tests use the full `docs/data/seed_ingredients.csv` (24 seeds). Changing seed data or rubric without recapture will fail REG-V2 Batch A — this is **by design**. Any recapture changes the canonical_v1 baseline and requires review and sign-off.

## REG-V2 Batch A tests

Module: `backend/tests/test_reg_v2_batch_a.py`  
Marker: `@pytest.mark.golden`

| Test ID | Test function | Assertion |
|---------|---------------|-----------|
| REG-V2-001 | `test_reg_v2_001_phase2_total_score_matches_golden` | Phase 2 `total_score` per ingredient matches golden |
| REG-V2-002 | `test_reg_v2_002_phase1_ranked_order_matches_golden` | Phase 1 `ranked_ingredient_ids` order matches golden |
| REG-V2-003 | `test_reg_v2_003_weights_used_match_canonical_v1` | `weights_used` == `CANONICAL_WEIGHTS` (keys: `evidence`, `fasting_relevance`, …) |
| REG-V2-004 | `test_reg_v2_004_scoring_rubric_version_canonical_v1` | `scoring_rubric_version == "canonical_v1"` |
| REG-V2-005 | `test_reg_v2_005_evidence_quality_does_not_affect_total_score` | Quality assessments exist; scores match golden + DB |
| REG-V2-006 | `test_reg_v2_006_phase1_endpoint_runs_phase1_only` | `POST /api/runs` → 6 agents, phase1 |
| REG-V2-007 | `test_reg_v2_007_phase2_endpoint_runs_phase2_only` | `POST /api/runs/phase2` → 8 agents |
| REG-V2-008 | `test_reg_v2_008_ranked_api_backward_compatible` | Required v1 ranked fields present |
| REG-V2-009 | `test_reg_v2_009_no_v2_or_shadow_fields_in_ranked_response` | No v2/shadow keys in ranked JSON |
| REG-V2-010 | `test_reg_v2_010_mock_mode_no_live_retrieval_llm_scraping_pilot` | Mock-only; pilot route disabled |

**Note on REG-V2-003:** API `weights_used` uses dimension keys (`evidence`, not `evidence_score`). Weights map to rubric: evidence 25%, fasting relevance 20%, fasting fit 15%, safety 15%, compliance 10%, formulation 10%, consumer demand 5%.

## Not in Phase 11 (later batches)

- REG-V2 Batch B: v2 scoring unit tests (Phase 12)  
- REG-V2 Batch C: shadow field behaviour (Phase 13)  
- REG-V2 Batch D: export/claim guards (Phase 14)  

## Implementation gate

**Phase 12** (`evidence_score_v2` calculation module) may start only after:

1. Phase 11 merged  
2. All REG-V2 Batch A tests green in CI  
3. Golden files reviewed  

## Explicit statements

**Historical (Phase 11 at merge):**

- At the time of Phase 11, **`evidence_score_v2` was not implemented** in the codebase.
- Phase 11 added golden fixtures and REG-V2 Batch A only.

**Current (after Phase 12 — see [PHASE_12_SIGNOFF.md](PHASE_12_SIGNOFF.md)):**

- **`evidence_score_v2` calculation module exists** from Phase 12, but is **disabled by default** and **not wired** into ranking, API, UI, database persistence, reports, exports, formula building, dossiers, or claim generation.
- **`canonical_v1` remains the active scoring baseline** for `total_score` and ranking.
- Phase 11 golden tests remain the regression gate for unchanged product behaviour.

---

*Phase 11 adds tests and fixtures only.*
