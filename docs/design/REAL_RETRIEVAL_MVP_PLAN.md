# Real Retrieval MVP — implementation plan (Phase 19)

## Status

Design / implementation-readiness document. **No runtime changes in planning phase.**

## 1. Product capability improved

### Primary beneficiary: Scientific Evidence Agent

The agent (`backend/app/agents/evidence_agent.py`) already:

- Instantiates `EvidenceRetrievalService` from run `config["retrieval_mode"]`
- Retrieves per candidate ingredient via `retrieve_for_candidate()` in `evidence_grounding.py`
- Persists `evidence_sources`, `grounded_observations`, `evidence_quality_assessments`, `retrieval_mode`, and `retrieval_status` in agent output JSON
- Applies `assess_sources_for_ingredient()` (Phase 6) — registry/metadata flags, **not** wired to `total_score`

Phase 19 makes this path **discoverable, labelled, and test-gated** for internal users.

### Finish-line movement

| Statement | True? |
|-----------|-------|
| Advances Internal Local MVP → Internal Evidence MVP | **Yes** (evidence screening with real bibliographic/registry metadata) |
| Changes ranking | **No** |
| Makes claims customer-facing | **No** |
| Replaces mock agents | **No** — `AGENT_MODE=mock` remains; only retrieval source changes |

---

## 2. Retrieval mode strategy

### Current modes (`Settings.retrieval_mode`)

| Mode | Behaviour today | Phase 19 policy |
|------|-----------------|-----------------|
| `mock` | `MockEvidenceRetriever` only; `is_demo=True` | **Remain default** everywhere safe (CI, `.env.example`, golden REG-V2) |
| `disabled` | No sources; uncertainty observations | Unchanged |
| `live_optional` | `PubMedRetriever` + `ClinicalTrialsRetriever`; partial errors collected; empty → `status=error` | **Internal real path** — explicit enable only |

### Future behaviour rules

1. **Default safe:** `RETRIEVAL_MODE=mock` unless operator opts in.
2. **Explicit enable:** Document `RETRIEVAL_MODE=live_optional` in internal runbook; never default-on in CI or production-like env without auth (align with Phase 16–17 policy).
3. **Fail gracefully:** On network/adapter failure, append errors; do not synthesize PubMed/CT.gov records (existing `_live_result` behaviour).
4. **Empty live result:** Uncertainty observations (`no_sources`) — no fabricated titles/abstracts (existing `build_grounded_observations`).
5. **Labelling:** `EvidenceSource.is_mock=False` for live; titles prefixed `[RETRIEVAL]` in citations when not mock (`source_to_citation_dict`).
6. **Not proof:** Limitations on profiles and UI must state metadata screening ≠ efficacy substantiation.
7. **Registry ≠ efficacy:** Quality layer already flags `registry_record`, `metadata_only`, `registry_only` — UI must surface these (Phase 6 + `evidence_quality.py`).

### Timeouts

Keep `RETRIEVAL_TIMEOUT_SECONDS` (default 15s) on both adapters — no unbounded network calls.

---

## 3. Backend implementation plan

### Use existing components (do not duplicate)

| Component | Path | Role |
|-----------|------|------|
| Service | `app/services/evidence_retrieval_service.py` | Mode switch, dossier build, error aggregation |
| PubMed | `app/retrieval/pubmed.py` | E-utilities (no API key) |
| ClinicalTrials | `app/retrieval/clinical_trials.py` | API v2 metadata |
| Mock | `app/retrieval/mock_sources.py` | Default demo sources |
| Schemas | `app/retrieval/schemas.py` | `EvidenceSource`, grounding validation |
| Preview route | `app/api/routes/evidence.py` | Per-ingredient preview |
| Quality | `app/agents/evidence_quality.py` | Per-source assessments |

### Implementation tasks (future)

| ID | Task | Scoring impact |
|----|------|----------------|
| B-01 | Verify orchestrator passes `retrieval_mode` via `load_runtime_config()` — **already true** | None |
| B-02 | Add startup log line when `live_optional` enabled (may exist) — ensure visible | None |
| B-03 | Ensure agent output includes per-ingredient `retrieval_status` consistently for UI | None |
| B-04 | Optional: expose `retrieval_errors` summary at top level of evidence output if not already visible | None |
| B-05 | **Do not** add FSANZ/TGA/scraping adapters | — |
| B-06 | **Do not** change `RankingJudgeAgent` or `compute_total_score` | None |
| B-07 | Integration tests stay behind `@pytest.mark.integration` + `RUN_LIVE_RETRIEVAL_TESTS=1` | None |

### Store or compute live evidence?

**Store in agent output** (current behaviour):

- On pipeline completion, `agent_outputs.output_json` for `scientific_evidence` contains sources and assessments.
- **Pros:** Audit trail matches run; Evidence page is read-only replay; no second fetch.
- **Cons:** Larger JSON blobs — acceptable for MVP ingredient counts.

**Do not** add separate `evidence_retrieval_snapshots` table in Phase 19.

**Do not** re-fetch live evidence on every Evidence page load (page is read-only by design).

### Source typing

Each `EvidenceSource` already carries:

- `source_type`: `pubmed` | `clinical_trials` | …
- `is_mock`: bool
- `pmid`, `nct_id`, `evidence_level` (via quality assessment)

Implementation should ensure UI can derive:

| Display | Source |
|---------|--------|
| Mock | `is_mock=true` |
| Live PubMed | `is_mock=false` + `source_type=pubmed` |
| Live registry | `is_mock=false` + `source_type=clinical_trials` + quality flags |

---

## 4. Evidence Agent plan — option analysis

### Option A — Pipeline uses `EvidenceRetrievalService` when `RETRIEVAL_MODE=live_optional`

**Status:** Already implemented.

**Phase 19 work:** Documentation, UI, tests, operator runbook — minimal agent logic changes unless gaps found in audit.

### Option B — Pipeline mock; live only on preview endpoint

**Rejected as primary.** Would split truth between run artefacts (mock) and preview (live), confusing Internal Evidence MVP narrative.

**Allowed:** Keep `GET /api/evidence/preview` as developer sandbox; document that **run evidence** reflects mode at pipeline time.

### Option C — Per-run retrieval mode override

**Deferred.** Would need API flag or run creation parameter + persistence on `ResearchRun`. Env-level `RETRIEVAL_MODE` is enough for MVP.

### Recommendation

**Option A** with:

- Default `mock`
- Internal profile: `RETRIEVAL_MODE=live_optional` for real screening runs
- Evidence grades remain **category heuristics** — retrieval enriches sources/observations only

---

## 5. UI plan

### Current state

- `frontend/app/runs/[runId]/evidence/page.tsx` — loads persisted evidence via `getScientificEvidence`
- `EvidenceRunView` — shows mode, status, sources table, MOCK badge, `ClaimSafetyBadge` / `InlineEvidenceWarning`
- `EvidenceSafetyBanner` — mock/demo disclaimer

### Planned enhancements

| UI element | Behaviour |
|------------|-----------|
| Retrieval mode banner | Prominent: `mock` / `disabled` / `live_optional` with colour/badge |
| Live source count | “N live sources, M mock” when mixed (should not happen in single mode — but handle) |
| Registry warning | When `evidence_level` or assessment flags include registry/metadata-only |
| Metadata-only warning | e.g. `no_abstract`, `metadata_only` uncertainty flags |
| Partial retrieval | Show `grounding_errors` / retrieval error strings when adapters fail |
| Empty live | Clear “no sources retrieved — do not infer evidence” |
| Ranking disclaimer | Persistent: “Does not affect ranking or total_score” |
| Not proof | “Screening metadata only — not proof of efficacy” |
| Run vs settings | Prefer `output.retrieval_mode` from agent JSON over current server env |

### Optional (P2)

- Link from Evidence page to `GET /api/evidence/preview?ingredient=` for ad-hoc query (developer only)
- Show `RETRIEVAL_TIMEOUT_SECONDS` in internal debug footer

### Files likely touched (implementation)

- `frontend/components/EvidenceRunView.tsx`
- `frontend/components/EvidenceSafetyBanner.tsx` (mode-specific copy)
- `frontend/lib/types.ts` (if new display fields)
- `frontend/tests/EvidencePage.test.tsx`, `EvidenceRunView.test.tsx`

---

## 6. Test plan reference

Full RET suite: [REAL_RETRIEVAL_TEST_PLAN.md](../testing/REAL_RETRIEVAL_TEST_PLAN.md).

Mandatory on implementation PR:

- Full `pytest -v` (REG-V2 + AUTH-REG)
- Full frontend build/lint/typecheck/test
- `RUN_LIVE_RETRIEVAL_TESTS=1 pytest -m integration` — manual/CI optional job only

---

## 7. Data persistence decision

**Recommendation: persist via existing agent output only.**

| Approach | Verdict |
|----------|---------|
| Agent output JSON | **Yes** — already stores sources + mode |
| Separate DB table | **No** — Phase 19 |
| Live-only preview cache | **No** |
| Re-fetch on read | **No** |

**Auditability:** Operator runs Phase 2 with `live_optional`, then opens Evidence page — sees exactly what was retrieved at run time.

**Bloat control:** Limit `RETRIEVAL_LIMIT_PER_INGREDIENT` (currently 5); keep adapter per-source caps.

---

## 8. Not allowed in Phase 19 implementation

- Changing `canonical_v1`, weights, `compute_total_score`, or ranking agent logic
- Changing `/ranked` response shape or fields
- `canonical_v2`, `evidence_adjusted_experimental`
- Using live retrieval or registry metadata as **claim approval** or marketing substantiation
- Wiring retrieval or quality scores into ranking
- LLM calls (OpenAI, Anthropic, etc.)
- Web scraping (BeautifulSoup, Playwright, consumer sites)
- Consumer Insight data collection
- Pilot upload loop activation as product path
- Vector DB / RAG
- Production deployment or public exposure
- Default-on `live_optional` in CI or shared staging without auth
- Customer-facing v2 (`evidence_score_v2` in ranked, reports as proof)

---

## 9. Exit criteria (implementation sign-off)

1. All RET-001–RET-015 tests implemented and passing (integration tests opt-in).
2. REG-V2 Batch A: golden `total_score` and rank order unchanged with `live_optional` pipeline run (mocked network in unit tests; live optional in integration).
3. AUTH-REG and Phase 16 default tests still pass.
4. Frontend tests cover new banners/warnings.
5. `.env.example` still shows `RETRIEVAL_MODE=mock`.
6. Internal runbook documents how to run one real-evidence Phase 2 run locally.
7. README / product docs updated — **not** claiming Internal Evidence MVP complete unless explicitly scoped.

---

## 10. Operator runbook (draft — for implementation doc)

```bash
# Internal real-evidence run (local only)
cd backend
# Edit .env: RETRIEVAL_MODE=live_optional
alembic upgrade head
uvicorn app.main:app --reload --app-dir .

# New terminal — Phase 2 run (uses live retrieval for Scientific Evidence Agent)
curl -X POST http://127.0.0.1:8000/api/runs/phase2

# Dashboard: open run → Evidence tab
# Verify live sources, registry warnings, ranking disclaimer
```

Revert to `mock` after testing.

---

## References

- [PRODUCT_COMPLETION_ROADMAP.md](../product/PRODUCT_COMPLETION_ROADMAP.md)
- [ORIGINAL_PLAN_TRACEABILITY_MATRIX.md](../product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md)
- [PHASE_18_SIGNOFF.md](../build/PHASE_18_SIGNOFF.md)
- [agent_specification.md](../agents/agent_specification.md) — Scientific Evidence Agent
- [australia_claim_guardrails.md](../compliance/australia_claim_guardrails.md)
