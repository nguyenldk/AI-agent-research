# Real Retrieval MVP — test plan (Phase 19)

## Status

Planning only. Implement tests in `backend/tests/test_real_retrieval_mvp.py` (or extend `test_retrieval.py` / `test_scientific_evidence_grounding.py`) during Phase 19 implementation.

## Relationship to existing suites

| Suite | Role |
|-------|------|
| `test_retrieval.py` | Adapter URLs, mock/disabled modes, preview endpoint |
| `test_scientific_evidence_grounding.py` | Agent + live_optional with injected fetchers |
| `test_evidence_quality.py` | Registry/metadata/prohibited wording |
| `test_reg_v2_batch_a.py` | Golden `total_score`, rank order, `/ranked` |
| `test_auth_access.py` | Unchanged by retrieval |
| `tests/integration/test_retrieval_live.py` | Opt-in live network (`RUN_LIVE_RETRIEVAL_TESTS=1`) |

Phase 19 adds **RET-001–RET-015** as explicit gates before sign-off.

## Test environment fixtures (planned)

| Fixture | `RETRIEVAL_MODE` | Network |
|---------|------------------|---------|
| `retrieval_default_mock` | `mock` (default) | None |
| `retrieval_live_mocked` | `live_optional` | Mocked `PubMedRetriever` / `ClinicalTrialsRetriever` |
| `retrieval_live_integration` | `live_optional` | Real (integration marker only) |

Use same DB + golden patterns as `test_reg_v2_batch_a.py` for RET-006–RET-008.

---

## RET-001 — Default retrieval mode remains mock

**Given:** Fresh `Settings()` with no env overrides  
**When:** Reading `retrieval_mode`  
**Then:** `retrieval_mode == "mock"`  
**And:** `backend/.env.example` contains `RETRIEVAL_MODE=mock`

**Proves:** Safe default preserved.

---

## RET-002 — live_optional does not run unless explicitly enabled

**Given:** `Settings(retrieval_mode="mock")`  
**When:** `EvidenceRetrievalService.retrieve_for_ingredient("caffeine")`  
**Then:** All sources have `is_mock=True`  
**And:** PubMed/CT retrievers not invoked (mock patch)

**Given:** `Settings(retrieval_mode="live_optional")`  
**When:** Service retrieve with mocked adapters  
**Then:** Adapters invoked; `is_demo=False`

---

## RET-003 — Failed live retrieval returns uncertainty, not invented evidence

**Given:** `live_optional` with both adapters raising `URLError`  
**When:** Scientific Evidence Agent runs for one candidate  
**Then:** `evidence_sources` empty or only error-derived uncertainty  
**And:** No source with fabricated PMID/NCT not from adapter  
**And:** Grounded observation type `uncertainty` present

---

## RET-004 — ClinicalTrials registry records labelled metadata-only

**Given:** Normalized CT.gov study fixture (registry listing)  
**When:** `assess_sources_for_ingredient()`  
**Then:** `evidence_level` or flags indicate registry/metadata-only  
**And:** Assessment does not claim human clinical efficacy proof

---

## RET-005 — PubMed source shown as screening evidence, not proof

**Given:** PubMed source with abstract  
**When:** Quality assessment + UI payload fields  
**Then:** No `strong_human_evidence` band from metadata alone without gates  
**And:** Limitations or flags include title-only / screening context where applicable

---

## RET-006 — Live retrieval does not change total_score

**Given:** Golden Phase 2 run with `mock` vs `live_optional` (mocked live sources, deterministic fixtures)  
**When:** Compare `IngredientScore.total_score` per ingredient  
**Then:** Identical score map (same as AUTH-008 pattern)

**Maps to:** REG-V2-001, AUTH-008.

---

## RET-007 — Live retrieval does not change ranking order

**Given:** Same as RET-006  
**When:** Compare ranked ingredient order  
**Then:** Identical `rank` sequence

**Maps to:** REG-V2-002, AUTH-009.

---

## RET-008 — /ranked API unchanged

**Given:** Phase 2 run with `live_optional` (mocked network)  
**When:** `GET /api/runs/{id}/ranked`  
**Then:** Same schema as golden; `assert_no_v2_fields(ranked)`  
**And:** No `retrieval_mode` or live-source fields added to ranked payload

**Maps to:** REG-V2-009, AUTH-010.

---

## RET-009 — Evidence page shows retrieval mode and source warnings (frontend)

**Given:** Fixture evidence output with `retrieval_mode=live_optional`, mixed source types, registry assessment  
**When:** Render `EvidenceRunView`  
**Then:** Mode visible; registry/metadata warning visible; “does not affect ranking” visible

**Tool:** Vitest + Testing Library.

---

## RET-010 — Integration live tests remain opt-in

**Given:** Default `pytest` invocation  
**Then:** `tests/integration/test_retrieval_live.py` deselected or skipped  
**When:** `RUN_LIVE_RETRIEVAL_TESTS=1 pytest -m integration`  
**Then:** Live tests may run

**Proves:** CI does not require network.

---

## RET-011 — No scraping libraries used

**Given:** `app/retrieval/`, `app/services/evidence_retrieval_service.py`, `app/agents/evidence_agent.py`  
**When:** Static inspect / grep  
**Then:** No BeautifulSoup, playwright, scrapy imports

---

## RET-012 — No LLM calls used

**Given:** Retrieval and evidence agent modules  
**When:** Static inspect  
**Then:** No openai/anthropic/vertex client usage in retrieval path

---

## RET-013 — Timeout handling works

**Given:** `retrieval_timeout_seconds=0.01` and slow/mock hung fetcher  
**When:** Live retrieve  
**Then:** Error captured in `errors` list; no hang beyond reasonable test bound  
**And:** Service returns without uncaught exception

---

## RET-014 — Empty result set handled safely

**Given:** `live_optional` with adapters returning `[]`  
**When:** Agent execute  
**Then:** `retrieval_status` reflects error or empty state  
**And:** Uncertainty observation; no synthetic sources

---

## RET-015 — Source IDs stable enough for display/audit

**Given:** PubMed + CT normalize fixtures  
**When:** Build `EvidenceSource`  
**Then:** `source_id` deterministic for same input (e.g. `pubmed:{pmid}`, `ct:{nct_id}`)  
**And:** Grounding validation passes when observations cite those IDs

---

## Sign-off mapping

| Criterion | Tests |
|-----------|-------|
| Default mock | RET-001, RET-002 |
| Live explicit | RET-002 |
| Safe failures | RET-003, RET-013, RET-014 |
| Registry/metadata honesty | RET-004, RET-005 |
| No ranking/scoring change | RET-006, RET-007, RET-008 |
| UI labelling | RET-009 |
| No CI network | RET-010 |
| No scraping/LLM | RET-011, RET-012 |
| Audit IDs | RET-015 |

---

## CI recommendation

| Job | `RETRIEVAL_MODE` | Network |
|-----|------------------|---------|
| `backend-ci.yml` (default) | `mock` | No |
| Optional manual workflow | `live_optional` | Mocked in unit tests only |
| Optional integration job | `live_optional` | `RUN_LIVE_RETRIEVAL_TESTS=1` |

Do not add default-on live retrieval to PR CI.
