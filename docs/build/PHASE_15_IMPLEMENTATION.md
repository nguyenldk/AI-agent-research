# Phase 15 — Runtime Export/Claim Guard Enforcement

## Status

**Implementation completed · signed off** — [PHASE_15_SIGNOFF.md](PHASE_15_SIGNOFF.md)

| Item | Status |
|------|--------|
| Config flag | `ENABLE_EXPORT_CLAIM_GUARDS=false` (default) |
| Enforcement service | `backend/app/services/export_guard_enforcement.py` |
| Route wiring | `GET .../report`, `GET .../dossiers/{id}`, `GET .../formulas` |
| REG-V2 Batch E | `backend/tests/test_reg_v2_batch_e.py` (REG-V2-065–088) |
| `canonical_v1` / ranking | **Unchanged** |

## Config

| Variable | Default | Description |
|----------|---------|-------------|
| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` | When `true`, export-like routes validate artefacts before response |

Documented in `backend/.env.example` and `Settings.enable_export_claim_guards`.

## Behaviour

### Flag off (default)

- No guard calls on HTTP path
- Responses unchanged (body and headers)
- No `export_guard_*` JSON on success

### Flag on

| Route | Validation | Pass | Fail |
|-------|------------|------|------|
| `GET .../report` | `validate_customer_facing_artifact(markdown)` | 200 + same body; optional `X-Export-Guard-*` headers | 422 structured detail |
| `GET .../dossiers/{ingredient_id}` | Same | Same | Same |
| `GET .../formulas` | Per-formula `suggested_claims` + text | Same JSON body | 422 |

**Not guarded:** `/ranked`, `/dossiers` (list), `/evidence-v2-preview`, `/agents/*`, POST runs.

### 422 detail shape

`export_guard_enabled`, `export_guard_passed`, `export_guard_blocked`, `export_guard_review_required`, `export_guard_violations`, `export_guard_warnings`, `customer_facing_allowed`, `message`.

`externally_approved` is never set to `true`.

## Supporting changes

| File | Change |
|------|--------|
| `app/exports/report.py` | Claims-to-avoid section no longer embeds literal prohibited phrases (avoids guard false positives on mock reports) |
| `app/compliance/export_claim_guard.py` | `missing_australian_disclaimer` severity → `review` (triggers 422 when guards enabled) |

These do **not** change scoring, ranking, or pipeline agent logic.

## Tests

Run:

```bash
cd backend
alembic upgrade head
pytest -v
```

REG-V2 Batch E: REG-V2-065–088. Re-run Batches A–D with full suite.

## Sign-off

Create `PHASE_15_SIGNOFF.md` after audit. Prerequisites: all REG-V2 batches green; disabled mode backward compatible; enabled mode blocks unsafe exports without mutating DB scores.
