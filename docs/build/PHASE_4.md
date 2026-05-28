# Phase 4 — Controlled Evidence Retrieval Foundation

## Purpose

Phase 4 adds a **retrieval layer** for PubMed and ClinicalTrials.gov with normalized `EvidenceSource` records and citation grounding scaffolding. It does **not** change Phase 1–3 run behaviour, canonical scoring, or mock agent pipelines.

Goals:

- Safe defaults (`RETRIEVAL_MODE=mock` or `disabled`)
- Normalized evidence objects traceable by `source_id`
- Developer preview endpoint only (`GET /api/evidence/preview`)
- Unit tests that never call live APIs by default

Out of scope (Phase 4):

- Real LLM generation, claim writing, consumer scraping, formula optimization
- Wiring retrieval into ranking/scoring or `research_runs`
- TGA/FSANZ live retrieval, pilot loop, deployment/auth

## Environment variables

| Variable | Default | Values | Description |
|----------|---------|--------|-------------|
| `RETRIEVAL_MODE` | `mock` | `mock`, `disabled`, `live_optional` | Controls retrieval adapters |
| `RETRIEVAL_TIMEOUT_SECONDS` | `15` | number | HTTP timeout for live adapters |

Existing variables unchanged: `AGENT_MODE=mock`, `PIPELINE_VERSION`, etc.

## Modules

| Path | Role |
|------|------|
| `backend/app/retrieval/schemas.py` | `EvidenceSource`, `ScientificEvidenceDossier`, grounding helpers |
| `backend/app/retrieval/base.py` | Adapter protocol |
| `backend/app/retrieval/mock_sources.py` | Mock/demo sources (default) |
| `backend/app/retrieval/pubmed.py` | PubMed E-utilities (live when mode allows) |
| `backend/app/retrieval/clinical_trials.py` | ClinicalTrials.gov API v2 |
| `backend/app/retrieval/normalize.py` | Raw → `EvidenceSource` normalization |
| `backend/app/services/evidence_retrieval_service.py` | Mode switch orchestration |
| `backend/app/api/routes/evidence.py` | Preview API |

## API (developer preview)

```
GET /api/evidence/preview?ingredient=caffeine&limit=10
```

Response includes `retrieval_mode`, `is_demo`, `sources`, and optional `dossier`. Does not create runs or alter scores.

## How to run mock retrieval

```powershell
cd backend
$env:RETRIEVAL_MODE = "mock"
uvicorn app.main:app --reload
```

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/evidence/preview?ingredient=caffeine"
```

All mock sources are labelled `[MOCK/DEMO]` and set `is_mock: true`.

## How to run optional live retrieval (manual)

```powershell
$env:RETRIEVAL_MODE = "live_optional"
uvicorn app.main:app --reload
```

Live mode calls:

- PubMed E-utilities (`esearch` + `esummary`)
- ClinicalTrials.gov API v2 (`/studies`)

No API keys required. Use only for manual developer checks; CI/unit tests do not enable this mode for network calls.

## Disable retrieval entirely

```powershell
$env:RETRIEVAL_MODE = "disabled"
```

Preview returns `status: "disabled"` and an empty source list.

## Citation grounding rules

- Every `EvidenceSource` has a stable `source_id` and `citation_text`.
- `ScientificEvidenceDossier.observations` reference `source_ids` that must exist in `sources` when live grounding validation runs.
- Mock mode: all sources are demo-labelled; do not treat as medical evidence.

## Current limitations

- Preview endpoint is developer-only; Phase 5 wires retrieval into the Scientific Evidence Agent (see `docs/build/PHASE_5.md`).
- No abstract fetch from PubMed esummary in minimal adapter (title/metadata only).
- No disease-treatment or weight-loss claim generation.
- No integration with dossier export or ranking formula.
- `live_optional` may return errors when offline; errors are listed in the response.

## Verification

```powershell
cd backend
alembic upgrade head
pytest -v
```

Integration tests with real network (opt-in): marked `@pytest.mark.integration` and excluded from default runs.
