# Phase 13 — Shadow API/UI Implementation

## Status

**Implementation completed · signed off** — [PHASE_13_SIGNOFF.md](PHASE_13_SIGNOFF.md)

| Item | Status |
|------|--------|
| `ENABLE_EVIDENCE_V2_PREVIEW` | **false** (default) |
| Dedicated preview endpoint | `GET /api/runs/{run_id}/evidence-v2-preview` |
| `/ranked` API | **Unchanged** — no v2 fields |
| `canonical_v1` / `total_score` / ranking | **Unchanged** |
| Persistence of v2 | **None** |
| REG-V2 Batch C | `backend/tests/test_reg_v2_batch_c.py` (REG-V2-023–038) |
| Planning source | [PHASE_13_PLANNING.md](PHASE_13_PLANNING.md) |

## Backend

- **Config:** `Settings.enable_evidence_v2_preview` ← `ENABLE_EVIDENCE_V2_PREVIEW` (default `false`).
- **Route:** `backend/app/api/routes/evidence_v2_preview.py` — returns **404** when disabled.
- **Service:** `backend/app/services/evidence_v2_preview.py` — loads persisted `scientific_evidence` agent output only; calls `compute_evidence_score_v2()` from Phase 12 module.
- **Schemas:** `backend/app/schemas/evidence_v2_preview_api.py` — response flags (`preview_only`, `affects_ranking`, etc.) and disclaimers.

No DB migrations. No writes to `ingredient_scores`. No retrieval, LLM, or scraping from preview path.

## Frontend

- **Env:** `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false` (default).
- **API client:** `getEvidenceV2Preview()` in `frontend/lib/api.ts`.
- **UI:** Collapsible **Evidence v2 preview (internal)** panel on Evidence page only (`EvidenceV2PreviewPanel`).
- **Ranked page:** Optional neutral link to Evidence `#v2-preview` when flag on — **no v2 score column**.

## Tests

- Backend: REG-V2 Batch C (`test_reg_v2_batch_c.py`).
- Frontend: `frontend/tests/EvidenceV2Preview.test.tsx`.

## Enable locally (internal only)

```bash
# backend/.env
ENABLE_EVIDENCE_V2_PREVIEW=true

# frontend/.env.local
NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=true
```

Both flags must be true for UI + API preview. Backend alone gates the endpoint; frontend alone hides the panel.

## Evidence v2 status (documentation)

As of Phase 13, `evidence_score_v2` has a **gated internal preview API/UI path**. It remains disabled by default, shadow-only, non-ranking, non-persistent, and is **not** used by `canonical_v1`, `total_score`, ranking, `/ranked`, persistence, formulas, dossiers, reports, exports, or claims. See [README.md](../../README.md) and [PHASE_13_SIGNOFF.md](PHASE_13_SIGNOFF.md).

## Out of scope (unchanged)

Formulas, dossiers, reports, exports, claim generation, formula builder, pilot loop, pgvector, live retrieval from preview display.
