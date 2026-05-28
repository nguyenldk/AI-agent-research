# Product completion roadmap

**Last updated:** Phase 19 planning (Real Retrieval MVP — not implemented)

This is the single roadmap from current state → finished functional app. Safety phases (11–17) protected invariants; **from Phase 18 onward every phase must improve a real product capability or remove a blocker to one.**

---

## Original product vision

Build a **Robin-inspired multi-agent AI system** for discovering, ranking, and improving ingredients for a **fasting-compatible powder drink or beverage** for the **Australian market**.

### Target benefits

- Appetite control support
- Hydration
- Clean energy
- Mental clarity
- Fasted training support
- Fasting adherence
- Low/no sugar, low calorie
- Should not obviously break a fast
- Good taste and easy to mix

### Original 10-agent architecture

| # | Agent |
|---|--------|
| 1 | Ingredient Discovery Agent |
| 2 | Scientific Evidence Agent |
| 3 | Consumer Insight Agent |
| 4 | Safety Agent |
| 5 | Australian Compliance and Claims Agent |
| 6 | Formulation Feasibility Agent |
| 7 | Ingredient Ranking Judge Agent |
| 8 | Formula Builder Agent |
| 9 | Pilot Data Analysis Agent |
| 10 | Research Report Generator Agent |

---

## Finish-line definitions

See [FUNCTIONAL_APP_DEFINITION_OF_DONE.md](FUNCTIONAL_APP_DEFINITION_OF_DONE.md) for full criteria.

| Tier | One-line definition |
|------|---------------------|
| **Internal Local MVP** | End-to-end mock/heuristic R&D tool on localhost — honest labels, no business decisions |
| **Internal Evidence MVP** | + real retrieved evidence for internal screening — **ranking still canonical_v1** |
| **Production Product** | Deployed, authenticated, compliance workflow — human sign-off for external claims |

---

## Current status (honest)

### What is functional now

| Capability | Status |
|------------|--------|
| Phase 1 pipeline (6 agents) | **Functional** — mock/heuristic, runs to completion |
| Phase 2 pipeline (8 agents) | **Functional** — adds formula + report |
| Ranked ingredients API + UI | **Functional** — `canonical_v1`, golden-locked |
| Formulas, dossiers, report | **Functional** — mock-generated artefacts |
| Scientific evidence in run | **Functional** — mock retrieval default; live opt-in |
| Evidence quality assessments | **Functional** — does not change scores |
| Evidence v2 shadow preview | **Functional when flagged** — internal only, default off |
| Export claim guards | **Functional when flagged** — default off |
| Internal token auth | **Functional when flagged** — default off locally |
| Next.js dashboard | **Functional** — browse runs and artefacts |
| CI (backend + frontend) | **Present** — GitHub Actions workflows |
| Developer evidence preview API | **Functional** — `GET /api/evidence/preview` |

### What is mock / stub only

| Item | Status |
|------|--------|
| All agent reasoning | **Mock** — `AGENT_MODE=mock` only |
| Discovery expansion | **Mock** — seed CSV + heuristic mapping |
| Ranking scores | **Heuristic** — rubric + mock agent inputs, not clinical trials |
| Formula / report text | **Mock** — templates + heuristics, no LLM |
| Consumer Insight Agent | **Stub** — registered, **not in active pipeline** |
| Pilot Data Analysis Agent | **Stub** — registered, **not in active pipeline** |
| Pilot CSV upload | **Storage only** — route gated off by default |
| Consumer demand signals | **Missing** — no real market data |
| LLM summarisation | **Missing** |
| Retrieval-driven scoring | **Missing** — retrieval does not change `total_score` |

### What is partially built (do not re-build from zero)

| Item | Status |
|------|--------|
| PubMed / ClinicalTrials retrieval | **Implemented** behind `RETRIEVAL_MODE=live_optional` |
| Evidence grounding + quality | **Implemented** in Scientific Evidence Agent |
| Internal auth | **Implemented** — Bearer token, Phase 17 |
| Export guards (library + runtime) | **Implemented** — Phase 14–15 |

### What is deferred

- OAuth/JWT / enterprise SSO
- Public or customer deployment
- Consumer scraping or unlicensed data collection
- Pilot feedback loop in active pipeline
- Vector DB / RAG
- `canonical_v2`, v2 ranking, `evidence_adjusted_experimental`
- Dedicated download/export product surface
- Automated claim generation for market

### What is not allowed yet (without explicit phase approval)

- Changing `canonical_v1`, `total_score`, ranking, or `/ranked` shape
- Customer-facing `evidence_score_v2`
- Default-on preview or export guards in shared environments without auth
- Therapeutic or disease-treatment claim generation
- Scraping consumer sites

---

## Status against finish lines

| Finish line | Met? | Notes |
|-------------|------|-------|
| **Internal Local MVP** | **Yes** (Phase 18) | See [PHASE_18_SIGNOFF.md](../build/PHASE_18_SIGNOFF.md) |
| **Internal Evidence MVP** | **No** | Live retrieval exists but is not the default product path; no LLM evidence narrative |
| **Production Product** | **No** | No deployment, no IdP, no compliance workflow productization |

---

## Recommended phase sequence (functional path)

Phases 0–17: **Complete** (scaffolding, retrieval foundation, dashboard, v2 shadow, guards, CI, auth). See [PHASE_DECISION_LOG.md](PHASE_DECISION_LOG.md).

| Phase | Name | Goal | Product capability improved |
|-------|------|------|----------------------------|
| **18** | Internal Local MVP freeze | Truth-in-labelling + control docs | **Clarity** — declare what the app is today |
| **19** | Real Retrieval MVP | Productize existing `live_optional` retrieval (UI + tests + runbook) | Scientific Evidence Agent + Evidence UI — [PHASE_19_PLANNING.md](../build/PHASE_19_PLANNING.md) |
| **20** | Real LLM evidence summarisation | Summarise retrieved evidence in dossiers/reports | Report + dossier quality (internal only) |
| **21** | Real Consumer Insight | Replace stub with curated/imported signals | Consumer Insight Agent (pipeline decision required) |
| **22** | Pilot data loop | Upload + Pilot Analysis in workflow | Formula iteration inputs (internal only) |
| **23+** | Production path | Auth, deploy, monitoring, compliance workflow | Staging/production product |

**Phase 19 note:** Do not treat retrieval as greenfield. Extend `RETRIEVAL_MODE`, UI, and run defaults — do not change ranking.

**Phase 20–22 note:** Each phase must keep REG-V2 golden + AUTH-REG green unless an approved scoring phase is opened.

---

## Absolute guardrails (still apply)

Unchanged from Phases 11–17:

- `canonical_v1`, `total_score`, ranking, `/ranked` shape, golden baselines
- `evidence_score_v2` — internal/shadow only unless explicitly approved
- Preview and export guards — default off
- Auth — default off locally; fail closed in staging/production config

---

## How to use this document

Before starting any phase, read:

1. Which row in **Recommended phase sequence** you are implementing
2. [ORIGINAL_PLAN_TRACEABILITY_MATRIX.md](ORIGINAL_PLAN_TRACEABILITY_MATRIX.md) — what becomes less mock/stub
3. [FUNCTIONAL_APP_DEFINITION_OF_DONE.md](FUNCTIONAL_APP_DEFINITION_OF_DONE.md) — which finish line you advance
4. [PHASE_DECISION_LOG.md](PHASE_DECISION_LOG.md) — log the decision when done

---

## Related docs

- [README.md](../../README.md) — setup and API
- [fasting_drink_product_brief.md](fasting_drink_product_brief.md) — product inputs
- [PHASE_17_SIGNOFF.md](../build/PHASE_17_SIGNOFF.md) — auth foundations (complete)
