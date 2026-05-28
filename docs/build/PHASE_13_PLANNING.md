# Phase 13 — Shadow API/UI Exposure (Planning Only)

## Status

**Planning completed · Implementation completed · signed off** — [PHASE_13_SIGNOFF.md](PHASE_13_SIGNOFF.md) · [PHASE_13_IMPLEMENTATION.md](PHASE_13_IMPLEMENTATION.md)

| Item | Status |
|------|--------|
| Phase 13 objective | Plan gated shadow exposure of `evidence_score_v2` for internal users |
| Implementation | **Completed** — [PHASE_13_IMPLEMENTATION.md](PHASE_13_IMPLEMENTATION.md) |
| `evidence_score_v2` module (Phase 12) + Phase 13 preview | **Gated shadow preview · disabled by default · not in canonical ranking** |
| `canonical_v1` | **Active** for `total_score` and ranking |
| Ranked API | **Unchanged** (no `evidence_v2_preview` until Phase 13 implementation + flag) |
| REG-V2 Batch C | **Planned** — not implemented |

## Objective

Define how a **future** Phase 13 implementation may expose **read-only, shadow-only** evidence v2 preview information via API and dashboard — without changing production scoring, ranking, persistence, exports, or claims.

**Shadow-only:** preview informs internal screening; it must never be mistaken for regulatory substantiation or production rank.

## Deliverables

| Document | Purpose |
|----------|---------|
| [PHASE_13_PLANNING.md](PHASE_13_PLANNING.md) | This file — phase summary and sign-off criteria |
| [EVIDENCE_V2_SHADOW_API_UI_PLAN.md](../design/EVIDENCE_V2_SHADOW_API_UI_PLAN.md) | API shape, UI placement, config gate, error behaviour |
| [REG_V2_BATCH_C_PLAN.md](../testing/REG_V2_BATCH_C_PLAN.md) | Future test IDs REG-V2-023–032+ |

## Planning decisions (summary)

| Topic | Decision |
|-------|----------|
| **API** | **Option A (recommended):** dedicated `GET /api/runs/{run_id}/evidence-v2-preview` |
| **Ranked API** | **No new fields** when preview disabled; **no nested v2 on `/ranked` in Phase 13** |
| **UI** | Evidence page panel + optional neutral link from ranked (“Preview available”); **no v2 score badge on ranked table** |
| **Config** | `ENABLE_EVIDENCE_V2_PREVIEW=false` (default) |
| **Storage** | On-demand from persisted scientific_evidence agent output only |
| **Computation** | Call existing `compute_evidence_score_v2()` — no formula changes |

## Shadow-only principle

- `evidence_v2_preview` is **internal / read-only** screening.
- Must **not** replace `canonical_v1`, `total_score`, or rank order.
- Must **not** appear in reports, exports, dossiers, formulas, or claim generation.
- Must be **visually labelled** preview / shadow / non-ranking on every surface.

Detail: [EVIDENCE_V2_SHADOW_API_UI_PLAN.md §1](../design/EVIDENCE_V2_SHADOW_API_UI_PLAN.md#1-shadow-only-principle).

## Relationship to prior phases

| Phase | Relevance |
|-------|-----------|
| Phase 7 | Evidence page patterns, safety banners |
| Phase 11 | Golden `canonical_v1` — must stay green |
| Phase 12 | Pure v2 module — sole calculation entry point |
| Phase 14 | Export/claim guards — **planning completed** — [PHASE_14_PLANNING.md](PHASE_14_PLANNING.md) · **implementation not started** |

## Implementation gate (future)

Before merging Phase 13 implementation:

1. This planning reviewed and approved.
2. REG-V2 Batch A + B still pass.
3. REG-V2 Batch C implemented and green.
4. `ENABLE_EVIDENCE_V2_PREVIEW` defaults **false** in `.env.example` and CI.
5. Product/compliance review of UI copy (§6 of shadow plan).
6. No migrations unless separately approved (default: **no migrations**).

## Explicit baseline statements

- **`evidence_score_v2` remains disabled in production by default.**
- **`canonical_v1` remains the active scoring baseline.**
- **Phase 13 planning does not change runtime behaviour.**

## Next phase after implementation

**Phase 14** — Export/claim guard integration (Batch D). Not part of Phase 13.

---

*Planning documentation only. No application code modified in Phase 13 planning.*
