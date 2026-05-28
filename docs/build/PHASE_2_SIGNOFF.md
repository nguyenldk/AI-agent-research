# Phase 2 Sign-Off

## 1. Sign-off date

**23 May 2026** — clean sign-off approved after audit fixes (Phase 2 entrypoint enforcement, migration tests, ranked traceability) and verification (`alembic upgrade head`, `pytest -v`, API smoke tests).

## 2. Approved Phase 2 scope

Phase 2 extends the Phase 1 mock pipeline with formula concepts, ingredient dossiers, and research report export. Boundaries unchanged: mock mode only, no external systems, no UI, no pilot loop.

**Phase 1 (unchanged default)**

- `POST /api/runs` runs six agents only, regardless of `PIPELINE_VERSION` in environment:
  1. `ingredient_discovery`
  2. `scientific_evidence`
  3. `safety`
  4. `australian_compliance`
  5. `formulation_feasibility`
  6. `ingredient_ranking_judge`

**Phase 2 (explicit HTTP entry only)**

- `POST /api/runs/phase2` runs the Phase 1 chain plus:
  7. `formula_builder`
  8. `research_report_generator`

**Persistence (normalized tables)**

- Ranked ingredient scores (including excluded rows where applicable)
- Formula concepts
- Ingredient dossiers (Markdown)
- Research report (Markdown)

**Out of scope (Phase 2)**

- Real LLM calls, external retrieval, PubMed, ClinicalTrials.gov, FSANZ/TGA live retrieval, consumer scraping, pilot loop, full UI.

## 3. Completed features

- Eight-agent Phase 2 mock pipeline orchestrated after Phase 1 chain
- `persist_phase2_artifacts` writes scores, formulas, dossiers, and research report on completed Phase 2 runs
- Phase 2 retrieval APIs with `is_mock`, ranked traceability (`weights_used`, `scoring_rubric_version` = `canonical_v1`)
- Alembic migration `002_phase2_artifacts` (tables + `research_runs.pipeline_version`)
- Mock/demo labeling on citations, dossiers, and reports; disclaimers in report output
- Canonical scoring rubric enforced (`app/scoring/weights.py`)
- Audit fix: `POST /api/runs` always Phase 1; `POST /api/runs/phase2` only path to Phase 2
- README Windows PowerShell examples (`Invoke-RestMethod`, `curl.exe`)

## 4. API endpoints confirmed

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/runs` | Phase 1 run (6 agents) |
| `POST` | `/api/runs/phase2` | Phase 2 run (8 agents) |
| `GET` | `/api/runs/{id}` | Run summary |
| `GET` | `/api/runs/{id}/ranked` | Ranked ingredients + scoring traceability |
| `GET` | `/api/runs/{id}/formulas` | Formula concepts |
| `GET` | `/api/runs/{id}/dossiers` | Dossier index (preview) |
| `GET` | `/api/runs/{id}/dossiers/{ingredient_id}` | Single dossier Markdown |
| `GET` | `/api/runs/{id}/report` | Research report Markdown |
| `GET` | `/api/health` | Health check |

Phase 2 artifact endpoints return **400** if the run is not `pipeline_version=phase2`; invalid `run_id` returns **404**.

## 5. Database migrations confirmed

| Revision | Description |
|----------|-------------|
| `001` | Initial schema (Phase 0–1 + pilot tables placeholder) |
| `002` | Phase 2 artifacts: `ingredient_scores`, `formula_versions`, `ingredient_dossiers`, `research_reports`; `research_runs.pipeline_version` |

Verified:

- Fresh DB: `alembic upgrade 001` → Phase 2 tables absent; `upgrade head` → Phase 2 tables present and revision `002`
- App does **not** call `Base.metadata.create_all()` on startup (Alembic authoritative)
- Existing SQLite DB handling documented in README (delete DB or `alembic stamp head` if needed)

## 6. Test results

```text
pytest -v  →  33 passed, 0 failed
```

Includes: Phase 1/2 entrypoint enforcement, Phase 2 orchestration and API endpoints, migration `001`→`002`, mock citations, no LLM imports in agents, scoring rubric, loader errors, pilot route disabled by default.

## 7. Confirmed boundaries

| Boundary | Status |
|----------|--------|
| `AGENT_MODE=mock` only | Enforced (`NotImplementedError` for other modes) |
| No real LLM | Confirmed |
| No external retrieval | Confirmed |
| No PubMed | Confirmed |
| No ClinicalTrials.gov | Confirmed |
| No FSANZ/TGA live retrieval | Confirmed |
| No consumer scraping | Confirmed |
| No pilot loop | Pilot upload route gated (`ENABLE_PILOT_UPLOAD=false` default) |
| No full UI yet | Next.js scaffold only |

## 8. Current remaining P2 issues (deferred)

Non-blocking for Phase 2 sign-off; may be addressed in later phases or polish:

- Dossiers capped at top 5 ranked ingredients
- `ingredient_scores.ingredient_id` has no FK to `ingredients`
- Dossier list fallback can be improved later (empty DB edge case)
- Alembic `path_separator` deprecation warning in test output
- Phase 1 run summary includes empty `formulas` key
- Mock citation ID consistency can improve later (e.g. ranking `supporting_citation_ids`)

---

*Phase 3 work must not begin until Phase 3 scope is explicitly approved.*
