# REG-V2 Golden Baseline Capture Plan

**Status:** Phase 11 implemented — see [PHASE_11_GOLDEN_BASELINES.md](../build/PHASE_11_GOLDEN_BASELINES.md)  
**Resolves:** P9-AUD-004  
**Related:** [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) · [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](../design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md) · Phase 11 (future)

---

## Purpose

Freeze **`canonical_v1`** ranked outputs before any `evidence_score_v2` code merges so CI can prove:

- `total_score` is **byte-for-byte unchanged** when v2 is disabled  
- Ranking **order** is unchanged when v2 is disabled  
- API responses remain **backward compatible**  
- Shadow fields are **absent or ignored** in default mode  

---

## What must be captured (canonical_v1 only)

### Per fixture run

| Artifact | Source | Golden file (proposed) |
|----------|--------|-------------------------|
| Ranked list | `GET /api/runs/{run_id}/ranked` (Phase 2) or ranking agent JSON (Phase 1) | `ranked.json` |
| Per-ingredient scores | Same | embedded in `ranked.json` |
| Weights / rubric | Response `weights_used`, `scoring_rubric_version` | `ranked_meta.json` |
| Phase 2 checksums (optional) | dossiers top-5, formulas, report MD hash | `artifacts_sha256.json` |

### Per ranked ingredient (required fields in golden)

```json
{
  "ingredient_id": "caffeine",
  "rank": 1,
  "total_score": 78.45,
  "composite_score": 78.45,
  "recommendation": "include",
  "dimension_scores": {
    "evidence": 82.0,
    "fasting_relevance": 75.0,
    "fasting_fit": 80.0,
    "safety": 88.0,
    "compliance": 85.0,
    "formulation": 90.0,
    "consumer_demand": 60.0
  }
}
```

**Equality rules:**

- `total_score` and `composite_score`: compare as JSON numbers with **two decimal places** (match `round(..., 2)` in `compute_total_score`).  
- `dimension_scores`: each key rounded to **two decimal places** as stored today.  
- Order: `ranked_ingredients[]` ordered by `rank` ascending (DB order), not re-sorted in test unless documenting alternate.

---

## Fixture runs and ingredients

### Design goals

- **Deterministic:** `AGENT_MODE=mock`, `RETRIEVAL_MODE=mock`, fixed seed CSV, no live network.  
- **Representative:** cover shortlist, exclusions, tie-prone scores if any.  
- **Minimal:** smallest set that catches ranking/scoring regressions.

### Proposed fixture matrix

| Fixture ID | Pipeline | Trigger | Notes |
|------------|----------|---------|-------|
| `golden_phase1_mock_v1` | Phase 1 | `POST /api/runs` | Six agents; ranking agent output only (no DB `IngredientScore` rows) |
| `golden_phase2_mock_v1` | Phase 2 | `POST /api/runs/phase2` | Eight agents; persisted `IngredientScore` + ranked API |

**Environment lock file** (capture metadata, not secrets):

```json
{
  "capture_commit": "<git sha>",
  "capture_date": "ISO-8601",
  "agent_mode": "mock",
  "retrieval_mode": "mock",
  "pipeline_version_env": "phase1",
  "python_version": "3.11.x",
  "scoring_rubric_version": "canonical_v1"
}
```

Store as `backend/tests/fixtures/golden/canonical_v1_ranked/_capture_manifest.json`.

### Ingredient coverage

Golden Phase 2 run should include **≥8 ranked** ingredients from seed data (caffeine, L-theanine, electrolytes, etc.). Phase 1 golden stores ranking agent `ranked_ingredients` slice (top 12 shortlist logic).

**Do not** include live retrieval or pilot CSV in golden capture.

### Seed CSV and rubric dependency (intentional)

Golden fixtures assume the full **`docs/data/seed_ingredients.csv`** (24 ingredients) and **`canonical_v1`** weights unchanged. If either changes intentionally:

```bash
cd backend
python scripts/capture_canonical_v1_golden.py
pytest tests/test_reg_v2_batch_a.py -v
```

Recapture **changes the canonical_v1 baseline** — requires review and sign-off in the same PR as the rubric or seed change.

**Post–Phase 12:** REG-V2 Batch B validates the v2 **module only**; Batch A still proves product ranking unchanged. See [PHASE_12_SIGNOFF.md](../build/PHASE_12_SIGNOFF.md).

---

## Directory layout (Phase 11 implemented)

```text
backend/tests/fixtures/golden/canonical_v1_ranked/
  _capture_manifest.json
  golden_phase1_mock_v1/
    ranked.json
    ranking_agent_raw.json          # optional full agent output
  golden_phase2_mock_v1/
    ranked.json
    ranked_meta.json
    artifacts_sha256.json           # optional Phase 2
```

---

## Capture procedure (one-time, Phase 11)

1. Checkout signed-off commit **immediately before** first v2 code PR (tag e.g. `pre-evidence-v2-baseline`).  
2. Fresh DB: delete SQLite file or use ephemeral test DB.  
3. `alembic upgrade head`.  
4. Run capture script (future):  
   - `POST /api/runs` → save Phase 1 ranking output.  
   - `POST /api/runs/phase2` → save `run_id`, fetch `/ranked`, optional dossiers/report hashes.  
5. Normalize JSON (stable key order, float formatting to 2 dp).  
6. Human review PR: confirm mock labels, `scoring_rubric_version=canonical_v1`.  
7. Merge golden files; tag repo `canonical-v1-golden-YYYYMMDD`.

**Automation:** `backend/scripts/capture_canonical_v1_golden.py` (Phase 11 only — not created in Phase 10).

---

## How future tests prove equality (v2 disabled)

| Test ID | Golden comparison |
|---------|-------------------|
| REG-V2-001 | Load `golden_phase2_mock_v1/ranked.json`; run Phase 2 pipeline in test; assert every `total_score` matches |
| REG-V2-002 | Assert every `dimension_scores` key matches golden |
| REG-V2-003 | Assert `weights_used` == `CANONICAL_WEIGHTS`, `scoring_rubric_version` == `"canonical_v1"` |
| REG-V2-010 | Assert `ingredient_id` list in rank order matches golden |
| REG-V2-011 | Assert `composite_score` descending + documented tie-break |
| REG-V2-020 | Response must not include `evidence_score_v2` keys (or all null) when disabled |
| REG-V2-030 | Parse golden with v1-only client schema — no error |
| REG-V2-032 | `artifacts_sha256.json` matches after Phase 2 run |

**Test implementation:** `@pytest.mark.golden` module `tests/test_reg_v2_canonical_baseline.py` (Phase 11).

**On intentional rubric change:** New sign-off + re-capture golden + update manifest commit.

---

## API backward compatibility verification

| Check | Method |
|-------|--------|
| Required fields unchanged | JSON Schema or pydantic model for v1 ranked item still validates golden |
| No new required fields | OpenAPI diff: v2 fields optional only |
| Default response shape | CI snapshot: `ranked.json` keys ⊆ allowed v1 set when `EVIDENCE_SCORING_MODE=disabled` |
| Phase 1 clients | Phase 1 runs do not call `/ranked`; golden uses agent JSON — document separately |

---

## REG-V2 implementation batches

### Batch A — Before any v2 scoring code (Phase 11)

| IDs | Focus |
|-----|--------|
| REG-V2-001, 002, 003 | Score equality |
| REG-V2-010, 011 | Rank order |
| REG-V2-030, 031, 032 | API + pipeline regression |

### Batch B — Before v2 calculation merge (Phase 12 gate)

| IDs | Focus |
|-----|--------|
| SR-01–SR-10 (proposal §5) | Safety rules in unit tests |
| Mock-only null, mock pool isolation | P8B-AUD-001/002 tests |
| Prohibited / unsafe caps | P8B-AUD-003 unit tests |
| Strong band SH-01–SH-09 | P8B-AUD-005 tests |

### Batch C — Before shadow API/UI (Phase 13)

| IDs | Focus |
|-----|--------|
| REG-V2-020, 021 | Shadow absent/ignored when disabled |
| Shadow field shape tests | Optional keys only |

### Batch D — Before export/claim use (Phase 14)

| IDs | Focus |
|-----|--------|
| EXP-V2-001–008 | Export/claim guards (see implementation plan §4) |

---

## Risks if golden skipped

| Risk | Impact |
|------|--------|
| Silent `total_score` drift | Rank order changes without review |
| False confidence in “unchanged” tests | Tests compare to stale inline expectations |
| API breaking change undetected | Dashboard/clients break on shadow fields |

**Mitigation:** Phase 11 is **mandatory** before Phase 12 merge.

---

*Planning only. No golden files or test code added in Phase 10.*
