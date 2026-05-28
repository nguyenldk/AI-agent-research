# Phase 14 — Export & Claim Guard Integration (Planning Only)

## Status

**Planning completed · Implementation completed** — [PHASE_14_IMPLEMENTATION.md](PHASE_14_IMPLEMENTATION.md)

| Item | Status |
|------|--------|
| Phase 14 objective | Plan deterministic export/claim guards for customer-facing artefacts |
| Implementation | **Completed** (guard module + Batch D; routes not wired) — [PHASE_14_IMPLEMENTATION.md](PHASE_14_IMPLEMENTATION.md) |
| `canonical_v1` | **Active** for `total_score` and ranking |
| `evidence_score_v2` preview | **Gated internal only** (Phase 13) — must not leak into exports |
| REG-V2 Batch D | **Planned** — not implemented |
| REG-V2 Batch A / B / C | **Must remain green** at Phase 14 implementation |

## Objective

Define **implementation-readiness** for export and claim guard integration so that reports, dossiers, formulas, exports, and any future claim-related outputs **cannot accidentally** use `evidence_score_v2`, `evidence_v2_preview`, or evidence artefacts in unsafe or customer-facing ways.

**Phase 14 is not about changing rankings.** It is not about making v2 customer-facing. It is about **protecting outbound artefacts**.

## Deliverables

| Document | Purpose |
|----------|---------|
| [PHASE_14_PLANNING.md](PHASE_14_PLANNING.md) | This file — phase summary, boundaries, sign-off criteria |
| [EXPORT_CLAIM_GUARD_PLAN.md](../design/EXPORT_CLAIM_GUARD_PLAN.md) | Guard principles, artefact matrix, classification, architecture |
| [REG_V2_BATCH_D_PLAN.md](../testing/REG_V2_BATCH_D_PLAN.md) | Future test IDs REG-V2-039–054+ |

## Planning decisions (summary)

| Topic | Decision |
|-------|----------|
| **Guard style** | Pure deterministic module — **no LLM**, no live retrieval, no scraping |
| **Reuse** | Extend `classify_claim_safety_for_text` / `find_prohibited_claims` from `evidence_quality.py` where possible |
| **Customer-facing** | Block or flag — never auto-approve from `evidence_score_v2` alone |
| **Preview endpoint** | Unchanged; guards apply to **export paths**, not preview read path |
| **Ranking** | Guards **must not** alter `total_score`, rank order, or `/ranked` |
| **Config** | Optional future `ENABLE_EXPORT_CLAIM_GUARDS=true` (default **false** until implementation phase approves) — TBD in implementation PR |

## Export/claim guard principle (summary)

1. `evidence_v2_preview` and `evidence_score_v2` are **internal screening only**.
2. Customer-facing exports must **not** include v2 preview fields, v2 scores as claim substantiation, or internal rationale copied as approved claims.
3. Mock/demo evidence must **never** support customer-facing claims.
4. Registry-only / metadata-only evidence must **never** be described as proof of efficacy.
5. `prohibited_claim` → **block** external use.
6. `unsafe_therapeutic_claim` → **review required**; must not ship as approved language.

Detail: [EXPORT_CLAIM_GUARD_PLAN.md §1](../design/EXPORT_CLAIM_GUARD_PLAN.md#1-exportclaim-guard-principle).

## Relationship to prior phases

| Phase | Relevance |
|-------|-----------|
| Phase 6–7 | Evidence quality + dashboard disclaimers (screening only) |
| Phase 12 | `compute_evidence_score_v2()` — input to guards, not approval source |
| Phase 13 | Shadow preview — must not leak into exports (Batch C substring guard → Batch D structured guard) |
| Phase 14 impl | Pure guard module + Batch D tests + optional validation metadata on export |

## Implementation boundary (future)

### Allowed in Phase 14 implementation

- `backend/app/compliance/export_claim_guard.py` (or equivalent) — pure functions
- `backend/tests/test_reg_v2_batch_d.py` — REG-V2-039–054+
- Optional structured validation result on export routes (non-breaking when guards off)
- Internal warning banners in API error detail or `guard_warnings[]` JSON
- Documentation updates

### Not allowed in Phase 14 implementation

- Change `canonical_v1`, `total_score`, ranking, or `/ranked` API shape
- Persist `evidence_score_v2` to DB
- Wire v2 into formulas, dossiers body generation logic as **substantiation**, or customer-facing claims
- Auto-approve claims from v2 score or preview
- Real LLM, scraping, pilot loop, pgvector, `canonical_v2`, `evidence_adjusted_experimental`
- Remove or weaken Phase 13 preview gating

## Implementation gate (future)

Before merging Phase 14 implementation:

1. This planning reviewed and approved.
2. REG-V2 Batch A, B, C still pass.
3. REG-V2 Batch D implemented and green.
4. Product/compliance review of blocked-claim copy and disclaimer preservation.
5. No migrations unless separately approved (default: **no migrations**).
6. Git + recommended CI gates from README enforced or acknowledged.

## Sign-off criteria (Phase 14 implementation)

| Criterion | Required |
|-----------|----------|
| REG-V2 Batch A passes | ✅ |
| REG-V2 Batch B passes | ✅ |
| REG-V2 Batch C passes | ✅ |
| REG-V2 Batch D passes | ✅ |
| `canonical_v1` unchanged | ✅ |
| Ranking unchanged | ✅ |
| `/ranked` unchanged, no v2 fields | ✅ |
| No v2 in customer-facing exports | ✅ |
| Prohibited claims blocked | ✅ |
| Unsafe therapeutic → review or block | ✅ |
| Mock/demo not used as proof | ✅ |
| Registry/metadata not used as proof | ✅ |
| Australian disclaimer present in reports/dossiers | ✅ |
| No LLM/scraping/live retrieval/pilot/vector DB added | ✅ |

## Explicit baseline statements

- **Phase 14 planning does not change runtime behaviour.**
- **`canonical_v1` remains the active scoring baseline.**
- **Evidence v2 preview remains internal, gated, and non-ranking.**

## Planning verdict

**PHASE 14 PLANNING PASS** — implemented and signed off. See [PHASE_14_SIGNOFF.md](PHASE_14_SIGNOFF.md).

---

*Implementation complete. Runtime route enforcement deferred to Phase 15+ planning.*
