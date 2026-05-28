# Phase 7 — Dashboard Evidence Visibility (Read-Only)

## Purpose

Phase 7 adds **read-only evidence transparency** to the Next.js dashboard. Users can inspect Scientific Evidence Agent output from a completed run: sources, grounded observations, quality assessments, and claim-safety classifications.

This is a **UI/transparency phase only**. It does not change scoring, ranking, agent logic, or retrieval behaviour.

## What is displayed

Route: `/runs/[runId]/evidence`

| Section | Content |
|---------|---------|
| Safety banner | `[MOCK/DEMO OUTPUT]`, disclaimer, screening-not-efficacy notice |
| Summary | `retrieval_mode`, `retrieval_status`, agent confidence |
| Evidence sources | `source_id`, type, title, citation, links, mock indicator |
| Grounded observations | type, statement, `source_ids`, confidence, limitations |
| Quality assessments | evidence level, study type, confidence, claim safety, uncertainty flags |
| Grounding errors | If present in persisted output |

## Backend

Uses existing read-only endpoint (no new routes):

```
GET /api/runs/{run_id}/agents/scientific_evidence
```

- Returns persisted agent JSON only
- Does not create `research_runs`
- Does not call retrieval
- Does not mutate data

## Safety UX

- Mock sources labelled **MOCK**
- Registry/metadata records show: *Metadata/registry record only — not proof of efficacy*
- Mock sources show: *Mock/demo source — not live literature*
- `prohibited_claim` shows: *Potentially unsafe claim language detected*
- Page states evidence quality **does not affect ranking scores**

## Scoring invariant

Evidence quality assessments remain **display-only**. `canonical_v1`, `total_score`, and ranking order are unchanged.

## Limitations

- Read-only persisted output — no live retrieval from the UI
- No rich Markdown renderer for evidence (structured tables/lists)
- No frontend automated test suite yet (`npm test` not configured; see P7-AUD-001)
- Phase 1 and Phase 2 runs both expose Evidence nav (scientific evidence agent runs in Phase 1 pipeline)

## Frontend verification

```powershell
cd frontend
npm run build
npm run lint
npm run typecheck
```

## Phase 8

**Not started.** No evidence-informed scoring, no new retrieval sources, no auth/deployment.

---

*Reference: [PHASE_6_SIGNOFF.md](PHASE_6_SIGNOFF.md)*
