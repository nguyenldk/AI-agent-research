# Phase 14 — Export & Claim Guard Implementation

## Status

**Implementation completed · signed off** — [PHASE_14_SIGNOFF.md](PHASE_14_SIGNOFF.md)

| Item | Status |
|------|--------|
| Pure guard module | `backend/app/compliance/export_claim_guard.py` |
| Schemas | `backend/app/schemas/export_claim_guard.py` |
| REG-V2 Batch D | `backend/tests/test_reg_v2_batch_d.py` (REG-V2-039–064) |
| API/route wiring | **Not wired** — guards are library + tests only (no export behaviour change) |
| `canonical_v1` / ranking | **Unchanged** |

## Guard module

Deterministic functions:

- `classify_claim_text()`
- `detect_prohibited_claim_language()`
- `detect_v2_preview_leakage()`
- `detect_mock_evidence_leakage()`
- `detect_registry_as_proof_language()`
- `guard_export_claims()`
- `validate_customer_facing_artifact()`

Reuses `find_prohibited_claims` / `classify_claim_safety_for_text` from `evidence_quality.py`. No LLM, retrieval, DB, or ranking side effects.

## Usage (internal)

```python
from app.compliance.export_claim_guard import validate_customer_facing_artifact

result = validate_customer_facing_artifact(report_markdown)
if result.blocked:
    raise ValueError(result.violations)
```

Future Phase 14+ PR may wire guards behind `ENABLE_EXPORT_CLAIM_GUARDS` on export routes — **not enabled in this implementation**.

## Tests

REG-V2 Batch D: 039–054 required + 055–064 recommended extras. Re-run Batch A/B/C with full suite.

## Sign-off

[PHASE_14_SIGNOFF.md](PHASE_14_SIGNOFF.md) — guard foundation only; **runtime route enforcement not active**.
