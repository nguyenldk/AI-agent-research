# Phase 0–1 Sign-Off

## 1. Date of sign-off

**21 May 2026** — approved pending successful local verification on the developer machine (`pip install`, `alembic upgrade head`, `pytest -v`, backend smoke tests).

## 2. Approved scope completed

- Project scaffold (backend FastAPI, SQLAlchemy, Alembic; frontend package scaffold only)
- Canonical docs: product brief, agent specification, scoring rubric, compliance guardrails, seed ingredients CSV
- Database schema via Alembic (no `create_all()` on startup)
- Config loaders with validation (brief, seeds, scoring, compliance)
- Mock-mode agent implementations for Phase 1 pipeline agents
- Pydantic output schemas for all 10 agents (Phase 1 runners + Phase 2+ stubs)
- Orchestrator with `PIPELINE_VERSION` and `AGENT_MODE` configuration
- API: health, `POST /api/runs`, `GET /api/runs/{id}`, agent output endpoints
- Canonical scoring engine (weights locked to rubric)
- Audit fixes: pilot upload gated, Alembic-only schema, Phase 1 default pipeline, mock enforcement

## 3. Tests passed

Last verified suite (backend):

```text
pytest -v  →  25 passed
```

Coverage includes: app import / TestClient, Phase 1 orchestrator (6 agents), Phase 2 config-only path, loader errors, fresh DB Alembic upgrade, 10-agent schema validation, mock citations, non-mock mode rejection, pilot route disabled by default, scoring weights.

## 4. Current default pipeline: phase1 only

`PIPELINE_VERSION=phase1` (default). Six agents, in order:

1. `ingredient_discovery`
2. `scientific_evidence`
3. `safety`
4. `australian_compliance`
5. `formulation_feasibility`
6. `ingredient_ranking_judge`

## 5. Current AGENT_MODE: mock only

`AGENT_MODE=mock` (default). Any other value raises `NotImplementedError` at runtime validation.

## 6. Known limitations

- All agent outputs are deterministic mock/demo data; citations are labeled `[MOCK/DEMO]`
- Consumer Insight, Pilot Data Analysis, and Research Report Generator exist as schemas/stubs only (not in default pipeline)
- No dossier or research report markdown export
- Pilot CSV upload route disabled unless `ENABLE_PILOT_UPLOAD=true` (requires `python-multipart`)
- Compliance output is risk screening only — not legal or medical advice
- Existing local SQLite DBs created before Alembic-only migration may need delete + `alembic upgrade head` or `alembic stamp head`

## 7. Phase 2 is not yet active by default

Phase 2 pipeline code (`formula_builder` as seventh agent) is present but **not** run unless `PIPELINE_VERSION=phase2` is set explicitly. Default API runs and documentation assume Phase 1 only.

## 8. Not included in Phase 0–1

- **No real LLM** calls or API keys
- **No external retrieval** (PubMed, FSANZ, consumer sources, etc.)
- **No full UI** (Next.js scaffold only)
- **No pilot loop** (upload/analysis workflow is Phase 4; placeholder tables only)

---

*Do not begin Phase 2 implementation until Phase 2 scope is explicitly approved.*
