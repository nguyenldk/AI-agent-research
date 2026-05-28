# Phase 12 — Evidence Score V2 Pure Module

## Status

**Implemented · Signed off · Not wired to production**

Sign-off: [PHASE_12_SIGNOFF.md](PHASE_12_SIGNOFF.md)

| Item | Status |
|------|--------|
| `app/scoring/evidence_v2.py` | **Pure calculation module** |
| `compute_evidence_score_v2()` | Callable from tests / future shadow phase only |
| `EVIDENCE_V2_MODULE_ENABLED_DEFAULT` | **`False`** |
| Pipeline / API / UI / DB | **Unchanged** |
| `canonical_v1` | **Active** for `total_score` and ranking |
| REG-V2 Batch A | **Still passing** |
| REG-V2 Batch B | **Implemented** (REG-V2-011–022) |

## Objective

Add a **disabled-by-default**, **pure**, **deterministic** `evidence_score_v2` calculator that implements Phase 9–10 safety rules without changing any production behaviour.

## Module API

```python
from app.scoring.evidence_v2 import (
    compute_evidence_score_v2,
    is_evidence_v2_module_enabled,
)

result = compute_evidence_score_v2(
    ingredient_id,
    evidence_quality_assessments=[...],
    grounded_observations=[...],
    evidence_sources=[...],
)
```

**Result fields:** `evidence_score_v2`, `band`, `display`, `claim_blocked`, `claim_review_required`, `strong_human_gates_passed`, `strong_human_gate_failures`, `mock_source_ids`, `real_source_ids`, `rationale`, `mock_audit_contribution_0_1` (audit-only).

## Safety rules implemented

| Rule | Behaviour |
|------|-----------|
| Mock-only | `evidence_score_v2 = null`, band `mock_demo_not_scored` |
| Mock pool | `A_mock` audit-only; never in `A_real` / top-k |
| `prohibited_claim` | Score `0`, `claim_blocked=true` |
| `unsafe_therapeutic_claim` | Cap ≤ 25, `claim_review_required=true` |
| Registry/metadata | Capped; cannot reach strong band |
| Strong band | SH-01–SH-09 gates (label only if score ≥ 75 after caps) |
| `formulation_context_missing` | ×0.95 uncertainty multiplier |
| Observation prohibited | Scanned via `classify_claim_safety_for_text` |

## Explicit non-goals (Phase 12)

- No calls from orchestrator, ranking, or API routes  
- No `evidence_v2_preview` on `/ranked`  
- No migrations or persistence  
- No frontend changes  
- No export/claim wiring (Phase 14)  

## Tests

| Suite | Path |
|-------|------|
| Unit | `backend/tests/test_evidence_score_v2.py` |
| REG-V2 Batch B | `backend/tests/test_reg_v2_batch_b.py` |
| REG-V2 Batch A (regression) | `backend/tests/test_reg_v2_batch_a.py` |

## Next phase

**Phase 13** — Shadow API/UI planning complete — [PHASE_13_PLANNING.md](PHASE_13_PLANNING.md) · [EVIDENCE_V2_SHADOW_API_UI_PLAN.md](../design/EVIDENCE_V2_SHADOW_API_UI_PLAN.md). Implementation not started; dedicated preview endpoint recommended; no ranking change.

---

*Phase 12 adds calculation module and tests only.*
