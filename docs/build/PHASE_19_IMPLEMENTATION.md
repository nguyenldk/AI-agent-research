# Phase 19 — Real Retrieval MVP (Implementation)

## Status

**Implementation complete** (2026-05-28). Awaiting audit/sign-off: `docs/build/PHASE_19_SIGNOFF.md`.

Planning: [PHASE_19_PLANNING.md](PHASE_19_PLANNING.md) · Design: [REAL_RETRIEVAL_MVP_PLAN.md](../design/REAL_RETRIEVAL_MVP_PLAN.md) · Tests: [REAL_RETRIEVAL_TEST_PLAN.md](../testing/REAL_RETRIEVAL_TEST_PLAN.md)

## Summary

Phase 19 productises existing `RETRIEVAL_MODE=live_optional` infrastructure without changing ranking, `total_score`, `/ranked`, or `canonical_v1`. The Scientific Evidence Agent now persists a **`retrieval_product_summary`** and aggregated **`retrieval_errors`** in existing `output_json`. The Evidence dashboard shows retrieval mode, live/mock counts, registry/metadata warnings, partial/empty states, and fixed screening disclaimers. Default remains **`mock`** in config, `.env.example`, and CI.

## Backend

| Area | Change |
|------|--------|
| `app/agents/evidence_retrieval_summary.py` | New — builds `RetrievalProductSummary` (counts, partial/empty flags, disclaimers) |
| `app/agents/evidence_agent.py` | Aggregates `retrieval_errors`; attaches `retrieval_product_summary` to output |
| `app/schemas/agents/evidence.py` | `RetrievalProductSummarySchema`, optional fields on `EvidenceOutput` |
| `EvidenceRetrievalService` | Unchanged behaviour — `mock` / `disabled` / `live_optional` |

## Frontend

| Area | Change |
|------|--------|
| `components/EvidenceRunView.tsx` | Retrieval panel, mode badge, disclaimers, partial/empty/errors |
| `components/EvidenceSafetyBanner.tsx` | Mode-aware banner (mock / live_optional / disabled) |
| `lib/evidenceRetrievalUx.ts` | Summary resolver + disclaimer constants |
| `lib/types.ts` | `RetrievalProductSummary`, extended `ScientificEvidenceOutput` |

Evidence page remains **read-only** — loads persisted agent JSON only.

## Tests

| Suite | Result |
|-------|--------|
| `backend/tests/test_real_retrieval_mvp.py` | RET-001–RET-015 (+ product summary assertion) |
| Full backend `pytest -v` | **208 passed**, 1 skipped, 1 deselected |
| Frontend build/lint/typecheck/Vitest | **31 passed** |
| Live integration (`RUN_LIVE_RETRIEVAL_TESTS=1`) | **Not run** (opt-in only) |

RET-009 covered by `frontend/tests/EvidenceRunView.test.tsx`.

## Operator notes

- **Default:** `RETRIEVAL_MODE=mock`
- **Live screening (internal):** set `RETRIEVAL_MODE=live_optional` before `POST /api/runs` or `/api/runs/phase2`; optional `RETRIEVAL_TIMEOUT_SECONDS`
- Live retrieval does **not** change scores or rank order
- Registry / title-only PubMed records are **metadata-only**, not efficacy proof

## Guardrails confirmed

- No `canonical_v1`, ranking, `/ranked`, golden baseline, auth, export, or schema migration changes
- No LLM, scraping, consumer insight, pilot loop, or vector DB
