# Phase 13 Sign-Off — Evidence V2 Shadow Preview (API/UI)

## Purpose

Sign off Phase 13: **gated, read-only, internal shadow exposure** of `evidence_score_v2` via a dedicated API endpoint and an Evidence-page UI panel — **without** changing `canonical_v1`, `total_score`, ranking, persistence, formulas, dossiers, reports, exports, or claim generation.

**Boundary statement:** **Preview exists; product ranking behaviour unchanged.**

## Scope

| In scope | Out of scope |
|----------|--------------|
| `GET /api/runs/{run_id}/evidence-v2-preview` (gated) | v2 fields on `/ranked` |
| `ENABLE_EVIDENCE_V2_PREVIEW=false` default | `canonical_v2`, `evidence_adjusted_experimental` |
| Preview service calling Phase 12 `compute_evidence_score_v2()` | DB migrations / v2 persistence |
| Evidence page collapsible internal panel (frontend flag) | Reports, exports, formulas, dossiers, claims using v2 |
| REG-V2 Batch C (023–038) | Live retrieval, LLM, scraping, pilot loop, vector DB from preview |

## Files created or updated (Phase 13)

| Path | Role |
|------|------|
| `backend/app/api/routes/evidence_v2_preview.py` | Gated preview route |
| `backend/app/schemas/evidence_v2_preview_api.py` | Response models + disclaimer |
| `backend/app/services/evidence_v2_preview.py` | Read-only preview builder |
| `backend/app/core/config.py` | `enable_evidence_v2_preview` flag |
| `backend/app/main.py` | Router registration |
| `backend/.env.example` | `ENABLE_EVIDENCE_V2_PREVIEW=false` |
| `backend/tests/test_reg_v2_batch_c.py` | REG-V2-023–038 |
| `backend/tests/test_reg_v2_batch_a.py` | Preview module in settings patch |
| `frontend/lib/evidenceV2Preview.ts` | Frontend gate helper |
| `frontend/lib/api.ts` | `getEvidenceV2Preview()` |
| `frontend/lib/types.ts` | Preview response types |
| `frontend/components/EvidenceV2PreviewPanel.tsx` | Internal panel + required copy |
| `frontend/app/runs/[runId]/evidence/page.tsx` | Panel when flag on |
| `frontend/app/runs/[runId]/ranked/page.tsx` | Neutral link only (no v2 column) |
| `frontend/.env.example` | `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false` |
| `frontend/tests/EvidenceV2Preview.test.tsx` | UI guardrail tests |
| `docs/build/PHASE_13_IMPLEMENTATION.md` | Implementation summary |

## Backend implementation summary

- **Default:** `enable_evidence_v2_preview=False` → endpoint returns **HTTP 404** with explicit detail.
- **When enabled:** Loads persisted `scientific_evidence` agent output via `Orchestrator.get_agent_output()` only; passes `evidence_quality_assessments`, `grounded_observations`, and `evidence_sources` into `compute_evidence_score_v2()`.
- **No** `db.commit()`, **no** `IngredientScore` updates, **no** retrieval service imports or calls in preview service/route.
- **Missing agent output:** `unavailable_reason=scientific_evidence_output_missing`, empty `ingredients` (not zero scores).

## Frontend implementation summary

- **Default:** `isEvidenceV2PreviewEnabled()` → `false` → panel not rendered.
- **When enabled:** Collapsible **Evidence v2 preview (internal)** on Evidence page only; loads preview on expand via `getEvidenceV2Preview()`.
- **Required copy** present in panel (ranking disclaimer, not customer-facing claim, medical/legal disclaimer, mock/registry warnings, claim-blocked warning).
- **Ranked page:** Optional neutral text link to Evidence `#v2-preview` when flag on; table columns remain Rank / Ingredient / Score (`total_score`) / Recommendation only.

## Config flags and defaults

| Flag | Layer | Default |
|------|-------|---------|
| `ENABLE_EVIDENCE_V2_PREVIEW` | Backend | `false` |
| `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | Frontend | `false` (unset → false) |

Both must be `true` for end-to-end UI preview. Backend alone gates the API.

## REG-V2 Batch C test map

| Test ID | Test function | Status |
|---------|---------------|--------|
| REG-V2-023 | `test_reg_v2_023_preview_disabled_by_default` | ✅ |
| REG-V2-024 | `test_reg_v2_024_ranked_unchanged_when_preview_disabled` | ✅ |
| REG-V2-025 | `test_reg_v2_025_preview_only_via_dedicated_endpoint` | ✅ |
| REG-V2-026 | `test_reg_v2_026_preview_does_not_change_total_score` | ✅ |
| REG-V2-027 | `test_reg_v2_027_preview_does_not_change_ranking_order` | ✅ |
| REG-V2-028 | `test_reg_v2_028_preview_does_not_persist_scores` | ✅ |
| REG-V2-029 | `test_reg_v2_029_mock_only_preview_null_band` | ✅ |
| REG-V2-030 | `test_reg_v2_030_ranked_backward_compat_separate_endpoint` | ✅ |
| REG-V2-031 | `test_reg_v2_031_preview_disclaimer_flags` | ✅ |
| REG-V2-032 | `test_reg_v2_032_exports_ignore_preview` | ✅ |
| REG-V2-033 | `test_reg_v2_033_missing_scientific_evidence_unavailable` | ✅ |
| REG-V2-034 | `test_reg_v2_034_prohibited_claim_blocked_in_preview` | ✅ |
| REG-V2-035 | `test_reg_v2_035_unsafe_therapeutic_review_in_preview` | ✅ |
| REG-V2-036 | `test_reg_v2_036_metadata_not_strong_in_preview` | ✅ |
| REG-V2-037 | `test_reg_v2_037_preview_no_live_retrieval` | ✅ |
| REG-V2-038 | `test_reg_v2_038_preview_uses_compute_module_only` | ✅ |

REG-V2 Batch A and Batch B re-run at sign-off (no regression).

## Test results (sign-off run)

### Backend

```text
cd backend
alembic upgrade head
pytest -v
→ 124 passed, 1 deselected
```

### Frontend

```text
cd frontend
npm run build      → success
npm run lint       → no ESLint warnings or errors
npm run typecheck  → success
npm test           → 27 passed (9 files)
```

## Explicit invariants (verified)

| Invariant | Status |
|-----------|--------|
| `canonical_v1` active for `total_score` and ranking | ✅ |
| `total_score` formula unchanged (Batch A golden + Batch C 026) | ✅ |
| Ranking order unchanged (Batch A golden + Batch C 027) | ✅ |
| `/ranked` API unchanged — no v2/shadow/preview fields (`phase2.py` ranked payload) | ✅ |
| Preview disabled by default (404 + hidden UI) | ✅ |
| Preview endpoint separate from `/ranked` | ✅ |
| v2 not persisted to `ingredient_scores` or other canonical tables | ✅ |
| v2 not used in formulas, dossiers, reports, exports, or claims (Batch C 032 + code search) | ✅ |
| `compute_evidence_score_v2` only in preview service + Phase 12 tests (Batch C 038) | ✅ |
| No real LLM in default flow (`AGENT_MODE=mock`) | ✅ |
| No scraping in preview path | ✅ |
| No live retrieval from preview (Batch C 037) | ✅ |
| No pilot loop / vector DB added | ✅ |
| No evidence v2 Alembic migrations | ✅ |

## Known limitations

- Preview is **internal screening only** — not regulatory substantiation or customer-facing claims.
- **Dual flags** required for full UI path; mismatched flags yield API 404 with hidden panel or panel with error.
- Mock-only runs return `evidence_score_v2=null`, `band=mock_demo_not_scored`.
- Disabled preview returns **404** (not a JSON “disabled” envelope).

## Canonical evidence v2 wording (for agents)

Use this meaning in README, rubric, and build docs:

> **As of Phase 13, `evidence_score_v2` has a gated internal preview API/UI path. It remains disabled by default, shadow-only, non-ranking, non-persistent, and is not used by formulas, dossiers, reports, exports, or claims.**

Do **not** say “not wired to API/UI” without a pre–Phase 13 historical qualifier. Prefer: **not wired into canonical ranking**, **not wired into reports/exports/claims**, or **available only through gated internal shadow preview**.

## Post-audit documentation trust cleanup (P1 resolved)

| ID | Resolution |
|----|------------|
| **P1-DOC-001** | README, `ingredient_scoring_rubric.md`, `MASTER_BUILD_PROMPT.md` updated — Phase 13 shadow preview documented; stale “not wired to API/UI” removed. |
| **P1-DOC-002** | README environment table includes `ENABLE_EVIDENCE_V2_PREVIEW` and `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` with dual-flag behaviour. |
| **P1-DOC-003** | `REG_V2_BATCH_C_PLAN.md` status → implemented; REG-V2-023–038 pass. |
| **P1-PROC-001** | Git unavailable in audit workspace documented; initialise git recommended before Phase 14+. |
| **P1-PROC-002** | Recommended CI gate documented in README (no workflow added). |

## Remaining risks before Phase 14

- Operators may enable preview in staging and mistake v2 for production rank without reading disclaimers (mitigated by copy + flags).
- Future Phase 14 export/claim work must **not** import preview endpoint or v2 fields without explicit new phase approval.
- **Git/CI unverified** until repository and CI are configured (see process notes above).

## Audit notes — P2/P3 (documented, not implemented)

| ID | Severity | Note |
|----|----------|------|
| **P2-SEC-001** | P2 | Preview endpoint has **no auth** when enabled — acceptable for local/internal dev only; **before public deployment**, protect with auth/internal access controls. |
| **P2-UX-001** / **P3-UX-001** | P2/P3 | Frontend flag on while backend off → link/panel may 404; **both flags must be true** for end-to-end preview; backend is authoritative; optional future: dual-flag integration test or clearer disabled UI. |
| **P2-TEST-001** | P2 | Export v2 guard in Batch C is **substring-only**; before Phase 14 implementation, design **REG-V2 Batch D** with semantic/structured export and claim guard assertions. |
| **P2-TEST-002** | P2 | No dual-flag integration test yet — add to test backlog in Phase 14 planning. |
| **P3-DOC-001** | P3 | `next lint` deprecation notice — cosmetic tooling; defer to frontend maintenance. |
| — | P2/P3 | Frontend `disclaimers` array vs backend `scoring_disclaimer` string — required copy inlined in panel. |
| — | P2/P3 | Internal preview table “v2 score” column on Evidence page only (not ranked table). |

**P0:** none · **P1:** none (after doc cleanup)

## Before Phase 14 planning

1. Confirm Phase 13 docs are current.
2. Confirm preview remains disabled by default.
3. Confirm `/ranked` has no v2 fields.
4. Confirm REG-V2 Batch A, B, and C pass.
5. Confirm **REG-V2 Batch D** export/claim guard tests are planned before implementation.
6. Confirm no public/customer-facing claim uses `evidence_score_v2`.
7. Confirm git/CI plan is in place or explicitly acknowledged as unavailable.

## Final sign-off statement

Phase 13 audit confirms shadow-only boundaries. **`canonical_v1` remains the sole production scoring path.** Evidence v2 preview is internal, gated, non-persisting, and non-ranking.

**Signed off:** Phase 13 — Evidence V2 Shadow Preview (API/UI)  
**Date:** 2026-05-24  
**Verdict:** **PHASE 13 SIGN-OFF PASS** (technical + documentation trust cleanup complete; P2/P3 items documented above, not blocking)

## Next allowed phase

**Phase 14 — planning completed:** [PHASE_14_PLANNING.md](PHASE_14_PLANNING.md) · [EXPORT_CLAIM_GUARD_PLAN.md](../design/EXPORT_CLAIM_GUARD_PLAN.md) · [REG_V2_BATCH_D_PLAN.md](../testing/REG_V2_BATCH_D_PLAN.md). **Implementation not started.** No v2 in production ranking or customer-facing claims until Phase 14 implementation is signed off.
