# Phase decision log

Concise record of phase decisions. **Update this table at the end of every phase.**

---

## Mandatory workflow — before starting a phase

1. **What original capability does this phase improve?** (agent, workflow, or finish line)
2. **Which finish line?** Internal Local MVP / Internal Evidence MVP / Production Product — see [FUNCTIONAL_APP_DEFINITION_OF_DONE.md](FUNCTIONAL_APP_DEFINITION_OF_DONE.md)
3. **What is the smallest useful deliverable?**
4. **What must not change?** (canonical_v1, ranking, `/ranked`, defaults, etc.)
5. **How will we know it works?** (tests, manual checks)
6. **What docs must be updated?** (roadmap, traceability matrix, this log, README if needed)
7. **What tests must pass?** (`pytest -v`, frontend build/lint/typecheck/test)

If the phase does **not** improve functional product capability, label it **blocker-removal** and name the capability it unlocks.

**Do not start a new safety-only phase** unless it unlocks real product functionality.

---

## Mandatory workflow — after completing a phase

1. **What changed?**
2. **What did not change?**
3. **Which original capability is now more complete?**
4. **What remains mock/stub?**
5. **What risk was reduced?**
6. **What new risk was introduced?**
7. **What is the next functional step?**

Add one row to the table below.

---

## Decision log

| Phase | Date | Decision | Why | Product capability improved | Files changed (summary) | Tests run | Remaining risk | Next step |
|-------|------|----------|-----|----------------------------|-------------------------|-----------|----------------|------------|
| 0–1 | 2026 (signed off) | Core API + Phase 1 pipeline | Foundation | Discovery → ranking workflow | `backend/app/orchestrator`, agents, DB | pytest | Mock-only | Phase 2 artefacts |
| 2 | signed off | Phase 2 artefacts | Formulas, dossiers, report | Formula Builder + Report in pipeline | `phase2.py`, agents, migrations 002 | pytest | Mock-only | Dashboard |
| 3 | signed off | Next.js dashboard | User-visible browse | Run + artefact UI | `frontend/` | frontend tests | No auth | Retrieval |
| 4 | signed off | Retrieval layer | Evidence inputs | PubMed/CT.gov adapters (opt-in) | `backend/app/retrieval/` | pytest | Not in scoring | Evidence agent grounding |
| 5 | signed off | Evidence agent grounding | Scientific Evidence quality | Grounded observations | `evidence_agent.py`, grounding | pytest | Mock default | Evidence quality |
| 6 | signed off | Evidence quality assessments | Screening context | Per-source QA (non-scoring) | `evidence_quality.py` | pytest | Not in total_score | Dashboard evidence UI |
| 7 | signed off | Evidence UI | Read evidence in dashboard | Evidence page | `frontend/app/runs/.../evidence` | vitest | — | Planning v2 |
| 8A | signed off | Frontend tests/polish | UX reliability | Tests + polish | `frontend/tests/` | vitest | — | v2 design |
| 8B–10 | planning | v2 design + REG plan | Future shadow scoring | Design only | `docs/design/` | — | Scope creep | Golden baselines |
| 11 | complete | REG-V2 Batch A golden | Lock canonical_v1 | Regression gate | `tests/test_reg_v2_batch_a.py`, golden JSON | pytest | — | v2 module |
| 12 | signed off | evidence_score_v2 module | Internal shadow math | Pure module, not wired | `scoring/evidence_v2.py` | pytest | Misuse if wired | Preview API |
| 13 | signed off | v2 preview API/UI | Internal screening view | Gated preview endpoint | `evidence_v2_preview.py`, frontend panel | REG-V2 C | v2 confusion | Export guards |
| 14 | signed off | Export guard library | Claim safety module | Pure guard + Batch D | `compliance/export_claim_guard.py` | pytest | Not on routes | Runtime guards |
| 15 | signed off | Runtime export guards | Block unsafe exports when enabled | Report/dossier/formula 422 | `export_guard_enforcement.py` | REG-V2 E | False sense of approval | Ops hardening |
| 16 | signed off | CI + ops docs | Repeatable verification | GitHub Actions, ops docs | `.github/workflows/`, `docs/ops/` | CI config | No auth yet | Auth planning |
| 17 | signed off | Internal token auth | Staging access control | Bearer + roles, default off | `backend/app/auth/`, frontend auth | AUTH-REG, pytest | Shared token weak | **Product direction** |
| **18** | **2026-05-28** | **Internal Local MVP freeze** | Stop guardrail drift; declare honest MVP | **Clarity + control docs** | `docs/product/*`, `PHASE_18_*`, README | pytest + frontend | Mock scores still misunderstood | **Phase 19 planning** |
| **19** | **2026-05-28** | **Real Retrieval MVP — implementation complete** | Productize `live_optional` labelling; default `mock`; no ranking change | **Scientific Evidence path** (toward Internal Evidence MVP) | `PHASE_19_IMPLEMENTATION.md`, `evidence_retrieval_summary.py`, Evidence UI, `test_real_retrieval_mvp.py` | pytest 208 pass; frontend 31 pass | Live API rate limits; mock/live confusion | **Phase 19 audit/sign-off** |
| 19 impl | not started | Real Retrieval MVP implementation | UI labelling + RET tests + runbook | Evidence page + tests | TBD | REG-V2 + RET + integration opt-in | Network flakiness | Phase 20 LLM |
| 20 | planned | LLM evidence summarisation | Better dossiers/reports | Report/dossier narrative | TBD | pytest + guard | Hallucinated claims | Phase 21 consumer |
| 21 | planned | Consumer Insight | Real demand signals | Consumer agent + pipeline? | TBD | pytest | Scraping/legal | Phase 22 pilot |
| 22 | planned | Pilot loop | Learn from trials | Pilot upload + analysis | TBD | pytest | Medical claims | Phase 23+ production |
| 23+ | planned | Production path | Deploy + IdP + compliance | Staging/production | TBD | full regression | Regulatory | — |

---

## Phase 18 entry detail

- **Decision:** Declare **Internal Local MVP complete** — mock/heuristic R&D tool only.
- **Why:** Scaffolding, dashboard, pipelines, CI, and auth foundations are sufficient for internal exploration; further guardrail phases without product features caused drift.
- **Not changed:** Scoring, ranking, API shapes, database schema, agent logic.
- **See:** [PHASE_18_MVP_FREEZE.md](../build/PHASE_18_MVP_FREEZE.md), [PHASE_18_SIGNOFF.md](../build/PHASE_18_SIGNOFF.md)
