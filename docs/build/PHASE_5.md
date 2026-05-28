# Phase 5 — Scientific Evidence Agent Grounding

## Purpose

Phase 5 connects the Phase 4 retrieval layer to the **Scientific Evidence Agent** in a controlled, mock-safe way. Retrieval enriches agent output with normalized sources and `source_id`-linked observations. It does **not** change canonical scoring, ranking weights, formula logic, or compliance/safety rules.

## How the agent uses retrieval

1. For each discovery candidate, the agent calls `EvidenceRetrievalService.retrieve_for_ingredient(name)`.
2. Retrieved `EvidenceSource` records are attached to agent output (`evidence_sources`).
3. Conservative `grounded_observations` are built and validated with `validate_agent_grounding()`.
4. Legacy `evidence_profiles` (grades, benefit assessments) remain for downstream ranking — grades stay heuristic.

## Retrieval modes

| `RETRIEVAL_MODE` | Agent behaviour |
|------------------|-----------------|
| `mock` (default) | `MockEvidenceRetriever`; all observations labelled `[MOCK/DEMO]` |
| `disabled` | No sources; uncertainty observations state “not assessed” |
| `live_optional` | PubMed + ClinicalTrials.gov metadata; observations cite `source_id` |

Configured via `load_runtime_config()` → `RunContext.config` (`retrieval_mode`, `retrieval_timeout_seconds`).

## Grounding rules

- Observations include: `observation_id`, `ingredient_id`, `observation_type`, `statement`, `source_ids`, `confidence`, `limitations`, `is_mock`.
- In `mock` / `live_optional`, non-uncertainty observations must cite valid `source_ids`.
- In `disabled`, only `uncertainty` observations without `source_ids` are allowed.
- Prohibited wording is blocked (e.g. proven, cures, guaranteed, treats disease, guaranteed weight loss).
- No disease-treatment or guaranteed outcome claims are generated.

## Output schema additions

`EvidenceOutput` now includes (additive):

- `retrieval_mode`, `retrieval_status`
- `evidence_sources`
- `grounded_observations` (run-level aggregate)
- `grounding_errors`

`EvidenceProfile` includes per-ingredient `grounded_observations` and `retrieval_status`.

## Limitations

- **Not clinical or regulatory evidence** — metadata screening and heuristic grades only.
- **No LLM** — statements are template-based and conservative.
- **Ranking unchanged** — `RankingJudgeAgent` still uses `overall_grade` from profiles; retrieval does not alter `total_score` or `canonical_v1` weights.
- **No full-text review** — PubMed adapter uses esummary metadata only.

## Future phases (out of scope)

- Real LLM synthesis with strict citation enforcement
- TGA/FSANZ live retrieval
- Consumer scraping, pilot loop, formula optimization driven by retrieval
- Wiring retrieval directly into scoring dimensions

## Verification

```powershell
cd backend
alembic upgrade head
pytest -v
```
