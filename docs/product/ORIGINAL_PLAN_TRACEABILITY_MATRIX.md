# Original plan traceability matrix

Maps every planned capability to **current implementation state**.  
**Active pipeline** = executed in `POST /api/runs` (Phase 1, 6 agents) or `POST /api/runs/phase2` (Phase 2, 8 agents).

Legend — **Current status:**

| Status | Meaning |
|--------|---------|
| **real** | Production-intent code path exists (may still be heuristic or opt-in) |
| **mock** | Deterministic demo/heuristic behaviour |
| **stub** | Registered agent or route exists; minimal placeholder output |
| **planned** | Documented in roadmap; not implemented |
| **missing** | Not present |

---

## 10 agents

| Original capability | Current status | Files implementing it | In active pipeline? | Internal Local MVP | Internal Evidence MVP | Production Product | Next required action |
|---------------------|----------------|----------------------|:-------------------:|:------------------:|:---------------------:|:------------------:|----------------------|
| Ingredient Discovery Agent | mock | `backend/app/agents/discovery_agent.py` | Yes (Phase 1/2) | Required | Required | Required | Phase 19+: optional LLM-assisted discovery (deferred) |
| Scientific Evidence Agent | mock + **real retrieval opt-in** | `backend/app/agents/evidence_agent.py`, `backend/app/services/evidence_retrieval_service.py`, `backend/app/retrieval/*` | Yes | Required | Required | Required | **Phase 19:** default internal real-retrieval workflow; keep ranking unchanged |
| Consumer Insight Agent | stub | `backend/app/agents/consumer_insight_agent.py` | **No** | Deferred | Planned | Required | **Phase 21:** curated/imported data; wire into pipeline only after data plan |
| Safety Agent | mock | `backend/app/agents/safety_agent.py` | Yes | Required | Required | Required | Optional LLM assist Phase 20+ (deferred) |
| Australian Compliance and Claims Agent | mock | `backend/app/agents/compliance_agent.py` | Yes | Required | Required | Required | Production: human compliance workflow Phase 23+ |
| Formulation Feasibility Agent | mock | `backend/app/agents/feasibility_agent.py` | Yes | Required | Required | Required | — |
| Ingredient Ranking Judge Agent | mock (canonical_v1) | `backend/app/agents/ranking_agent.py`, `backend/app/scoring/*` | Yes | Required | Required | Required | No change without approved scoring phase |
| Formula Builder Agent | mock | `backend/app/agents/formula_agent.py` | Yes (Phase 2 only) | Required | Required | Required | Phase 20: LLM assist from real evidence (internal) |
| Pilot Data Analysis Agent | stub | `backend/app/agents/pilot_analysis_agent.py` | **No** | Deferred | Deferred | Planned | **Phase 22:** enable upload + analysis in pipeline |
| Research Report Generator Agent | mock | `backend/app/agents/report_generator_agent.py`, `backend/app/exports/report.py` | Yes (Phase 2 only) | Required | Required | Required | Phase 20: LLM narrative from evidence (guarded) |

Pipeline definition: `backend/app/agents/registry.py` — `PHASE1_PIPELINE` (6), `PHASE2_PIPELINE` (8).

---

## Cross-cutting capabilities

| Original capability | Current status | Files implementing it | In active pipeline? | Internal Local MVP | Internal Evidence MVP | Production Product | Next required action |
|---------------------|----------------|----------------------|:-------------------:|:------------------:|:---------------------:|:------------------:|----------------------|
| Real retrieval (PubMed / ClinicalTrials) | **real (opt-in)** | `backend/app/retrieval/*`, `RETRIEVAL_MODE=live_optional` | Via Evidence Agent when mode set | Optional | **Required** | Required | Phase 19: productize default path + UI labels |
| Real LLM | missing | — | No | No | Optional | Required | Phase 20 |
| Consumer insight (market signal) | stub / missing | `consumer_insight_agent.py` (stub only) | No | No | Planned | Required | Phase 21 |
| Pilot loop (upload → analysis → iterate) | partial | `backend/app/api/routes/pilot.py`, `backend/app/services/pilot_import.py` | No (upload off) | No | No | Planned | Phase 22 |
| Iterative refinement (formula from feedback) | planned | — | No | No | No | Planned | Phase 22+ after pilot |
| Export / download (customer-facing) | partial | Markdown routes; guards when enabled | N/A | No | Optional | Required | Phase 23+ dedicated export workflow |
| Auth | **real (internal token)** | `backend/app/auth/*`, Phase 17 | N/A | Optional | Required (staging) | Required | Phase 23+ OAuth/JWT |
| CI | real | `.github/workflows/backend-ci.yml`, `frontend-ci.yml` | N/A | Required | Required | Required | Verify green on remote |
| Deployment | missing | `docs/ops/DEPLOYMENT_BLOCKERS.md` | N/A | No | Internal staging | Required | Phase 23+ |
| Compliance review workflow | partial | `backend/app/compliance/export_claim_guard.py`, Phase 15 runtime | N/A | No | Optional | Required | Human workflow Phase 23+ |
| Dashboard (runs, evidence, ranked, artefacts) | real | `frontend/app/*` | N/A | Required | Required | Required | Phase 19+: live-source badges |
| `canonical_v1` scoring | real | `backend/app/scoring/weights.py`, `engine.py` | Yes | Required | Required | Required | **Do not change** without approval |
| `evidence_score_v2` (shadow) | real (gated) | `backend/app/scoring/evidence_v2.py`, preview routes | No (preview only) | Optional | Optional | Internal only | Stay non-ranking |
| Golden regression (REG-V2) | real | `backend/tests/test_reg_v2_batch_*.py` | N/A | Required | Required | Required | Run on every scoring-touching change |
| FSANZ/TGA live retrieval | missing | — | No | No | No | Planned | Defer — separate approved phase |
| Vector DB / RAG | missing | — | No | No | No | No | Deferred |
| Scraping (consumer web) | missing | — | No | No | No | No | **Not allowed** without approval |

---

## Phase 1 vs Phase 2 user-visible outputs

| Output | Phase 1 | Phase 2 | Status |
|--------|---------|---------|--------|
| Ranked ingredients (agent JSON) | Yes | Yes (+ DB rows) | mock/heuristic |
| Formulas | No | Yes | mock |
| Dossiers | No | Yes | mock |
| Research report | No | Yes | mock |
| Scientific evidence detail | Yes | Yes | mock or live_optional sources |

---

## Deferred agents — user-visible impact today

- **Consumer Insight:** dossiers/report state “not available” / not run — see `backend/app/exports/dossier.py`, `report.py`
- **Pilot Analysis:** pilot upload 404 unless `ENABLE_PILOT_UPLOAD=true`; analysis never in pipeline

---

## Maintenance

Update this matrix at the end of every functional phase (see [PHASE_DECISION_LOG.md](PHASE_DECISION_LOG.md)).
