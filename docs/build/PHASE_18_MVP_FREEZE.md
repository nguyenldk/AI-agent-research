# Phase 18 — Internal Local MVP freeze

## Status

**Audit complete.** See [PHASE_18_SIGNOFF.md](PHASE_18_SIGNOFF.md).

## Objective

Closure and **truth-in-labelling** phase — not new science, scoring, or agent intelligence.

Answer: *Can we honestly call the current app an **Internal Local MVP**?*

Definition: [FUNCTIONAL_APP_DEFINITION_OF_DONE.md](../product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md) § A.

## Scope

| In scope | Out of scope |
|----------|----------------|
| Product control docs (`docs/product/*`) | Real LLM, retrieval ranking, canonical_v2 |
| Verify tests and docs | Consumer insight, pilot loop, deployment |
| README accuracy | Any scoring/ranking/API changes |
| Phase 18 sign-off if checklist passes | New safety-only phases |

## Audit checklist

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | All current tests pass | **Pass** | Backend: 193 passed, 1 skipped, 1 deselected. Frontend: 29 passed, build/lint/typecheck OK |
| 2 | Phase 17 sign-off exists | **Pass** | [PHASE_17_SIGNOFF.md](PHASE_17_SIGNOFF.md) |
| 3 | README states mock/heuristic, internal R&D, rankings not clinical/regulatory conclusions | **Pass** | README Limitations, Disclaimer, Evidence v2 status; updated product section |
| 4 | Consumer Insight and Pilot deferred | **Pass** | README Limitations; traceability matrix; registry not in pipeline |
| 5 | All 10 agents accounted for | **Pass** | See table below |
| 6 | Frontend labels mock/demo | **Pass** | `MockBanner`, `MOCK` badges, `EvidenceSafetyBanner`, site header |
| 7 | Auth / preview / export guards default-off | **Pass** | `config.py`, `.env.example`, Phase 16–17 sign-offs |
| 8 | No production deployment claimed | **Pass** | README, DEPLOYMENT_BLOCKERS, Phase 16–17 |
| 9 | No real evidence-based business decisions from mock scores | **Pass** | Product docs + disclaimers |
| 10 | Next roadmap clear | **Pass** | [PRODUCT_COMPLETION_ROADMAP.md](../product/PRODUCT_COMPLETION_ROADMAP.md) Phase 19+ |

## Ten agents — accounting

| Agent | Pipeline | Implementation | User-visible |
|-------|----------|----------------|--------------|
| Ingredient Discovery | Active (P1/P2) | mock | Seed-based candidates |
| Scientific Evidence | Active | mock default; live_optional | Evidence page + sources |
| Consumer Insight | **Not wired** | stub | “Not available” in dossiers |
| Safety | Active | mock | Agent output |
| Australian Compliance | Active | mock | Agent output |
| Formulation Feasibility | Active | mock | Agent output |
| Ranking Judge | Active | mock + **canonical_v1** | Ranked page |
| Formula Builder | Active (P2) | mock | Formulas page |
| Pilot Data Analysis | **Not wired** | stub | Upload off by default |
| Research Report Generator | Active (P2) | mock | Report page |

## Files created (Phase 18)

- `docs/product/README.md`
- `docs/product/PRODUCT_COMPLETION_ROADMAP.md`
- `docs/product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md`
- `docs/product/PHASE_DECISION_LOG.md`
- `docs/product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md`
- `docs/build/PHASE_18_MVP_FREEZE.md` (this file)
- `docs/build/PHASE_18_SIGNOFF.md`

## Files updated (Phase 18)

- `README.md` — product control links + “how to continue without losing vision”

## Explicit non-changes

- No changes to `backend/app/scoring/*`, ranking agents, `phase2.py` ranked handler, database migrations, or agent execute logic
- No LLM, scraping, pilot loop, or deployment implementation

## Verdict

**Internal Local MVP complete — mock/heuristic R&D tool only.**

## Next phase (proposed, not implemented)

**Phase 19 — Real Retrieval MVP:** productize existing `live_optional` retrieval as the default **internal** evidence path; do not change ranking or `total_score`.
