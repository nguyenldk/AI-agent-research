# Phase 4 Sign-Off — Controlled Evidence Retrieval Foundation

## Sign-off type

**Retrospective sign-off** based on current code, tests, and [PHASE_4.md](PHASE_4.md). Phase 4 was implemented before this document existed; this record closes the audit gap (P1-004).

## Objective

Add a **controlled evidence retrieval layer** (mock default, optional live PubMed / ClinicalTrials.gov metadata) with normalized `EvidenceSource` records and a developer preview endpoint — **without** changing canonical scoring, ranking, or Phase 1–2 pipeline contracts.

## Implemented components

| Path | Role |
|------|------|
| `backend/app/retrieval/schemas.py` | `EvidenceSource`, dossier helpers |
| `backend/app/retrieval/base.py` | Adapter protocol |
| `backend/app/retrieval/mock_sources.py` | Mock/demo sources (`[MOCK/DEMO]`) |
| `backend/app/retrieval/pubmed.py` | PubMed E-utilities (live when enabled) |
| `backend/app/retrieval/clinical_trials.py` | ClinicalTrials.gov API v2 |
| `backend/app/retrieval/normalize.py` | Normalization |
| `backend/app/services/evidence_retrieval_service.py` | Mode switch |
| `backend/app/api/routes/evidence.py` | `GET /api/evidence/preview` |

## Retrieval modes

| Mode | Default? | Behaviour |
|------|----------|-----------|
| `mock` | **Yes** | Demo sources; `is_mock: true`; `[MOCK/DEMO]` labels |
| `disabled` | No | Empty sources; evidence not assessed |
| `live_optional` | No | Live HTTP to PubMed + ClinicalTrials.gov; **manual / opt-in only** |

Environment: `RETRIEVAL_MODE` (default `mock`), `RETRIEVAL_TIMEOUT_SECONDS` (default `15`).

## API behaviour

`GET /api/evidence/preview?ingredient={name}&limit={n}`

- Developer preview only — does **not** create runs or alter scores.
- Documented in README and PHASE_4.md.

## Explicit invariants

| Invariant | Status |
|-----------|--------|
| Retrieval **not** wired into `canonical_v1` scoring | ✅ |
| Retrieval **not** wired into ranking sort | ✅ |
| Retrieval **not** wired into formula building logic | ✅ (enriches evidence agent only from Phase 5+) |
| Normal `pytest` does **not** perform live network retrieval | ✅ (`-m "not integration"`) |
| Live integration tests **opt-in only** | ✅ `RUN_LIVE_RETRIEVAL_TESTS=1` + `@pytest.mark.integration` |
| No API keys / secrets required for adapters | ✅ |

## Test evidence

| Suite | Coverage |
|-------|----------|
| `backend/tests/test_retrieval.py` | Mock/disabled modes, URL construction, parse-only live_optional (mocked `urlopen`) |
| `backend/tests/integration/test_retrieval_live.py` | Live smoke (deselected by default) |
| Phase 5+ regression tests | Evidence agent uses retrieval service without scoring change |

Sign-off run: `pytest -v` — retrieval tests included in full backend pass (108 passed, 1 deselected).

## Known notes

- Registry/metadata records are **not** proof of efficacy (enforced further in Phase 6 quality rules).
- Live retrieval is for developer checks only; production default remains mock.
- Phase 5 wires retrieval into the Scientific Evidence Agent; Phase 4 alone does not run agents.

## Final retrospective sign-off statement

**Phase 4 is retrospectively signed off.** Controlled evidence retrieval is implemented with safe defaults, opt-in live mode, and tests that prove retrieval does not alter canonical scoring or ranking.

---

*Retrospective sign-off: post-audit cleanup, May 2026.*
