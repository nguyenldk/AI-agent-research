# CI and Release Gate Plan (Phase 16)

## Status

Planning only. No workflows are created in this phase.

## Goal

Define mandatory CI gates so that future development cannot accidentally change:

- canonical_v1 scoring / `total_score`
- ranking logic / `/ranked` response shape
- evidence_score_v2 wiring or persistence
- preview isolation guarantees
- export/claim guard runtime behaviour (disabled-by-default; visible 422 on failure)

## Required CI commands (must be run in CI)

Backend:

```text
cd backend
alembic upgrade head
pytest -v
```

Frontend:

```text
cd frontend
npm run build
npm run lint
npm run typecheck
npm test
```

## Mandatory test gates by REG-V2 batch

### Batch A — canonical_v1 golden regression

Protect:

- `total_score` equality vs golden fixtures
- ranked order equality vs golden fixtures
- no v2/shadow leakage in ranked response

### Batch B — evidence_score_v2 pure module rules

Protect:

- deterministic evidence_score_v2 scoring behaviour
- prohibited/unsafe caps and review gating logic
- evidence_score_v2 does not mutate inputs

### Batch C — evidence-v2-preview isolation

Protect:

- preview disabled-by-default
- preview does not change ranking/total_score
- preview does not persist scores
- preview does not perform live retrieval/LLM/scraping/vector DB

### Batch D — export/claim guard library integration correctness

Protect:

- deterministic guard results
- mock/demo evidence blocked
- registry/metadata-as-proof blocked
- v2 leakage blocked
- failures visible (no silent stripping)

### Batch E — runtime export guard enforcement

Protect:

- `ENABLE_EXPORT_CLAIM_GUARDS` default is false
- disabled mode preserves report/dossier/formula responses (no guard metadata)
- enabled mode produces visible 422 detail for blocked/review-required artefacts
- `/ranked` unchanged and has no export_guard metadata
- preview endpoint unaffected by export guard enablement
- enforcement path has no LLM/retrieval/scraping/pilot/vector DB

## Flag-specific CI jobs (recommended minimum)

Create separate jobs (or matrix) to ensure flag-gated code paths are always validated:

1. Baseline job (safe defaults):
   - export guards disabled
   - evidence v2 preview disabled
2. Export guards enabled job:
   - `ENABLE_EXPORT_CLAIM_GUARDS=true`
   - keep evidence v2 preview disabled unless necessary for a dedicated test
3. Preview enabled job:
   - `ENABLE_EVIDENCE_V2_PREVIEW=true` and `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=true` (frontend job if applicable)
   - keep export guards disabled unless the cross-flag interaction is explicitly being tested

## Release gate checklist (must pass before deployment)

- CI completed successfully (including all mandatory jobs above)
- No modifications to golden fixtures without explicit sign-off
- No changes to canonical_v1 weights/ranking without “special approval”
- Environment config includes safe defaults
- Manual compliance check: confirm “internal-only” messaging remains in any UI surfaces

## Rollback gate

If deployment introduces unexpected 422 rates or visibility changes:

- rollback should be config-only (return flags to defaults)
- redeploy previous artefact

Rollback must not involve:

- canonical score/rank changes
- v2 persistence migrations

