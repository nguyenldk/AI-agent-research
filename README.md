# Fasting Drink Multi-Agent Research System

Robin-inspired pipeline for evidence-informed fasting drink ingredient research (Australia-first).

### Product status (read this first)

**Internal Local MVP is complete** — this is a **mock/heuristic internal R&D tool only**. It is not a clinical, regulatory, or commercial decision system.

- Rankings use **`canonical_v1`** heuristics — not real-world evidence strength.
- All agents run in **`AGENT_MODE=mock`** unless you later enable approved real retrieval/LLM phases.
- **Consumer Insight** and **Pilot Data Analysis** are stub/deferred (not in the active pipeline).
- Outputs are **internal R&D only** — do not use for FSANZ/TGA submissions or marketing claims.

**Single source of truth for finishing the app:** [docs/product/README.md](docs/product/README.md)

### Evidence v2 status

**As of Phase 13, `evidence_score_v2` has a gated internal preview API/UI path** (`GET /api/runs/{run_id}/evidence-v2-preview`, Evidence page panel). It remains **disabled by default** (`ENABLE_EVIDENCE_V2_PREVIEW=false`, `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false`), **shadow-only, non-ranking, non-persistent**, and is **not** used by `canonical_v1`, `total_score`, ranking, `/ranked` API, database persistence, formulas, dossiers, reports, exports, or claim generation. Production ranking and `total_score` use **`canonical_v1`** only.

*Historical note (pre–Phase 13):* the v2 calculation module existed from Phase 12 with **no** product-facing API/UI; Phase 13 added the gated shadow preview only.

**Phase 0–1 signed off** — [docs/build/PHASE_0_1_SIGNOFF.md](docs/build/PHASE_0_1_SIGNOFF.md)

**Phase 2 signed off** — [docs/build/PHASE_2_SIGNOFF.md](docs/build/PHASE_2_SIGNOFF.md)

**Phase 3 signed off** — [docs/build/PHASE_3_SIGNOFF.md](docs/build/PHASE_3_SIGNOFF.md) (Next.js mock dashboard available)

**Phase 4 signed off** — [docs/build/PHASE_4.md](docs/build/PHASE_4.md) · [docs/build/PHASE_4_SIGNOFF.md](docs/build/PHASE_4_SIGNOFF.md) (controlled evidence retrieval foundation)

**Phase 5 signed off** — [docs/build/PHASE_5.md](docs/build/PHASE_5.md) (Scientific Evidence Agent grounding)

**Phase 6 signed off** — [docs/build/PHASE_6_SIGNOFF.md](docs/build/PHASE_6_SIGNOFF.md) · [docs/build/PHASE_6.md](docs/build/PHASE_6.md) (evidence quality — does not affect scoring)

**Phase 7 signed off** — [docs/build/PHASE_7_SIGNOFF.md](docs/build/PHASE_7_SIGNOFF.md) · [docs/build/PHASE_7.md](docs/build/PHASE_7.md) (dashboard read-only evidence visibility; scoring unchanged)

**Phase 8 Option A signed off** — [docs/build/PHASE_8_OPTION_A.md](docs/build/PHASE_8_OPTION_A.md) · [docs/build/PHASE_8_OPTION_A_SIGNOFF.md](docs/build/PHASE_8_OPTION_A_SIGNOFF.md) (frontend tests + dashboard polish; scoring unchanged)

**Phase 8 Option B signed off (planning only)** — [docs/build/PHASE_8_OPTION_B.md](docs/build/PHASE_8_OPTION_B.md) · [docs/build/PHASE_8_OPTION_B_SIGNOFF.md](docs/build/PHASE_8_OPTION_B_SIGNOFF.md) · [docs/design/EVIDENCE_SCORING_V2_PROPOSAL.md](docs/design/EVIDENCE_SCORING_V2_PROPOSAL.md) — v2 **design only** at sign-off; **`canonical_v1` active** (see evidence v2 status above)

**Phase 9 signed off (planning only)** — [docs/build/PHASE_9_SIGNOFF.md](docs/build/PHASE_9_SIGNOFF.md) · [docs/build/PHASE_9_PLANNING.md](docs/build/PHASE_9_PLANNING.md) · [docs/design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md](docs/design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) — P1 design resolved; **no production v2 wiring**; **`canonical_v1` remains active**

**Phase 10 planning completed (documentation only)** — [docs/build/PHASE_10_PLANNING.md](docs/build/PHASE_10_PLANNING.md) · [docs/design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](docs/design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md) · [docs/testing/REG_V2_GOLDEN_BASELINE_PLAN.md](docs/testing/REG_V2_GOLDEN_BASELINE_PLAN.md) — implementation readiness; **`canonical_v1` unchanged**

**Phase 11 golden baselines (REG-V2 Batch A)** — [docs/build/PHASE_11_GOLDEN_BASELINES.md](docs/build/PHASE_11_GOLDEN_BASELINES.md) — at Phase 11 close, v2 was not in production; golden locks **`canonical_v1`** before Phase 12 module

**Phase 12 signed off (pure v2 module)** — [docs/build/PHASE_12_EVIDENCE_V2_MODULE.md](docs/build/PHASE_12_EVIDENCE_V2_MODULE.md) · [docs/build/PHASE_12_SIGNOFF.md](docs/build/PHASE_12_SIGNOFF.md) — `compute_evidence_score_v2()`; **not wired into canonical ranking** at Phase 12 close (preview added in Phase 13)

**Phase 13 signed off (shadow API/UI — gated preview)** — [docs/build/PHASE_13_SIGNOFF.md](docs/build/PHASE_13_SIGNOFF.md) · [docs/build/PHASE_13_IMPLEMENTATION.md](docs/build/PHASE_13_IMPLEMENTATION.md) — Evidence v2 preview is **internal, gated, shadow-only, and non-ranking**; **`ENABLE_EVIDENCE_V2_PREVIEW=false`** by default; **`canonical_v1` unchanged**

**Phase 14 signed off (export/claim guard foundation — not wired to routes)** — [docs/build/PHASE_14_SIGNOFF.md](docs/build/PHASE_14_SIGNOFF.md) · [docs/build/PHASE_14_IMPLEMENTATION.md](docs/build/PHASE_14_IMPLEMENTATION.md) — guard library + REG-V2 Batch D; **runtime export-route enforcement not active yet**; **no ranking/scoring/preview/persistence change**

**Phase 15 signed off (runtime export guard enforcement — gated)** — [docs/build/PHASE_15_SIGNOFF.md](docs/build/PHASE_15_SIGNOFF.md) · [docs/build/PHASE_15_IMPLEMENTATION.md](docs/build/PHASE_15_IMPLEMENTATION.md) — `ENABLE_EXPORT_CLAIM_GUARDS=false` default; guards **report / dossier / formulas** only when enabled; **canonical_v1 unchanged**

**Phase 16 signed off (operational hardening — foundations)** — [docs/build/PHASE_16_SIGNOFF.md](docs/build/PHASE_16_SIGNOFF.md) · [docs/build/PHASE_16_PLANNING.md](docs/build/PHASE_16_PLANNING.md) — CI workflows + ops/security docs + config-default tests + optional startup flag logging; **did not implement auth or public deployment**; **canonical_v1 unchanged**

**Phase 2** adds formula concepts, ingredient dossiers, and research report export (mock mode). **Phase 1 remains the default HTTP entrypoint** (`POST /api/runs`).

Evidence retrieval (Phases 4–5) enriches Scientific Evidence Agent output only. It does **not** change `canonical_v1` scoring, ranking weights, or formula logic. Default retrieval is **mock**; live PubMed / ClinicalTrials.gov adapters exist behind `RETRIEVAL_MODE=live_optional` (opt-in only).

## Stack

- Python 3.11+, FastAPI
- PostgreSQL or SQLite
- SQLAlchemy 2.0 + **Alembic** (authoritative schema creation)
- Next.js dashboard (`frontend/`) — Phase 3 mock-mode UI

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --app-dir .
```

### Start frontend (Phase 3 dashboard)

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open http://localhost:3000 — use **Runs** to start Phase 1 or Phase 2 and browse artifacts.

`alembic` and the API both use `DATABASE_URL` from the environment (or `.env`). Run migrations **before** starting the app.

### Existing SQLite database

If `alembic upgrade head` fails because tables already exist:

- Delete `backend/fasting_drink_research.db` and run `alembic upgrade head`, or
- Run `alembic stamp head` then `alembic upgrade head` if schema matches.

The app **does not** call `create_all()` on startup.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./fasting_drink_research.db` | Database URL |
| `AGENT_MODE` | `mock` | Only `mock` supported; no real LLM — other values raise `NotImplementedError` |
| `PIPELINE_VERSION` | `phase1` | Internal/orchestrator use only; **does not** change `POST /api/runs` |
| `RETRIEVAL_MODE` | `mock` | Evidence retrieval: `mock`, `disabled`, or `live_optional` (opt-in live only) |
| `RETRIEVAL_TIMEOUT_SECONDS` | `15` | HTTP timeout (seconds) for optional live PubMed / ClinicalTrials.gov adapters |
| `ENABLE_PILOT_UPLOAD` | `false` | Optional pilot CSV upload route; needs `python-multipart` if `true` |
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | **Backend:** gates `GET /api/runs/{run_id}/evidence-v2-preview` (404 when off). Internal shadow preview only; does not affect ranking or `total_score`. |
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | Frontend → backend (see `frontend/.env.example`) |
| `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | `false` | **Frontend:** shows Evidence page internal v2 preview panel when `true`. Does not add v2 to ranked table. |

**Evidence v2 preview flags:** Both default to `false`. **Backend** controls endpoint availability; **frontend** controls whether the Evidence page panel (and optional ranked-page link) appear. **Both must be `true` for end-to-end local preview.** Preview remains internal-only and non-ranking; backend flag is authoritative (frontend-only `true` can show UI that receives 404).

| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` | **Backend:** when `true`, validates `GET .../report`, `GET .../dossiers/{id}`, and `GET .../formulas` before response (422 on block). Does not affect ranking or preview. |

**Retrieval notes:** `mock` is the safe default. `live_optional` enables PubMed E-utilities and ClinicalTrials.gov API v2 (no API keys). Normal `pytest` runs do **not** call live networks; opt-in integration tests require `RUN_LIVE_RETRIEVAL_TESTS=1`.

## Phase 1 vs Phase 2

| | Phase 1 | Phase 2 |
|--|---------|---------|
| Agents | 6 | 8 (+ formula_builder, research_report_generator) |
| Output | Ranked ingredients in agent JSON | + normalized scores, formulas, dossiers, report Markdown |
| **HTTP trigger** | **`POST /api/runs`** | **`POST /api/runs/phase2` only** |
| Consumer / pilot agents | **Not in active pipeline** | **Not in active pipeline** |

**Active pipeline only:** Phase 1 = 6 agents; Phase 2 = 8 agents. Consumer Insight and Pilot Data Analysis are **registered** in code but **not executed** unless a future signed phase adds them. Pilot upload route is off by default (`ENABLE_PILOT_UPLOAD=false`).

`POST /api/runs` always runs Phase 1 (six agents), even if `PIPELINE_VERSION=phase2` is set in `.env`.

## Run Phase 1

```bash
curl -X POST http://localhost:8000/api/runs
```

Six agents: discovery → evidence → safety → compliance → feasibility → ranking.

### Windows PowerShell

`curl` in PowerShell is an alias for `Invoke-WebRequest` and often does not support `curl -X`. Use `Invoke-RestMethod` or `curl.exe`:

```powershell
$response = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/runs"
$response | ConvertTo-Json -Depth 10
```

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/runs
```

## Run Phase 2 (mock)

```bash
curl -X POST http://localhost:8000/api/runs/phase2
```

Eight agents: Phase 1 chain → **formula_builder** → **research_report_generator**.

### Windows PowerShell

```powershell
$response = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/runs/phase2"
$response | ConvertTo-Json -Depth 10
```

Retrieve artifacts (replace `{run_id}` from the Phase 2 response):

```powershell
$runId = $response.run_id
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/runs/$runId/ranked"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/runs/$runId/formulas"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/runs/$runId/dossiers"
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/runs/$runId/report"
```

Bash/curl:

```bash
curl http://localhost:8000/api/runs/{run_id}/ranked
curl http://localhost:8000/api/runs/{run_id}/formulas
curl http://localhost:8000/api/runs/{run_id}/dossiers
curl http://localhost:8000/api/runs/{run_id}/dossiers/{ingredient_id}
curl http://localhost:8000/api/runs/{run_id}/report
```

The ranked endpoint includes `weights_used`, `scoring_rubric_version` (`canonical_v1`), and per-ingredient `dimension_scores` / `total_score`.

## Evidence retrieval (Phases 4–5)

Developer preview (does not create runs or alter scores):

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/evidence/preview?ingredient=caffeine"
```

During pipeline runs, the Scientific Evidence Agent uses the same retrieval layer (`EvidenceRetrievalService`) per ingredient. See [docs/build/PHASE_4.md](docs/build/PHASE_4.md) and [docs/build/PHASE_5.md](docs/build/PHASE_5.md).

| `RETRIEVAL_MODE` | Behaviour |
|------------------|-----------|
| `mock` (default) | Demo sources labelled `[MOCK/DEMO]` |
| `disabled` | No sources; evidence marked not assessed |
| `live_optional` | Live PubMed + ClinicalTrials.gov metadata (manual / opt-in only) |

## Phase 3 dashboard

Mock-mode UI — connects to the existing API. Phase 7 adds read-only **Evidence** visibility per run. No auth, deployment, LLM, or live retrieval from the UI.

| Page | Purpose |
|------|---------|
| Overview (`/`) | Project summary and scope |
| Runs (`/runs`) | Start Phase 1 / Phase 2, view latest `run_id` |
| Run result | Agent executions and top-ranked preview |
| **Evidence** | Scientific evidence sources, observations, quality (Phase 1+ runs) |
| Ranked / Formulas / Dossiers / Report | Phase 2 artifacts (Phase 2 runs only) |

Every artifact view shows **[MOCK/DEMO OUTPUT]** and the site disclaimer footer.

**Windows:** In PowerShell, prefer `Invoke-RestMethod` over `curl -X` (see examples above).

### Phase 3 limitations

- Latest run stored in browser `localStorage` only (not a server session)
- Phase 1 runs cannot open Phase 2 artifact pages (API returns 400)
- Dossiers limited to top 5 ranked ingredients (backend)
- Markdown shown as plain preformatted text (no rich renderer)
- Requires backend running at `NEXT_PUBLIC_API_BASE_URL`

## Tests

```bash
cd backend
alembic upgrade head
pytest -v
```

Backend unit tests exclude live retrieval by default (`pytest.ini`: `-m "not integration"`). To run opt-in live network smoke tests:

```powershell
$env:RUN_LIVE_RETRIEVAL_TESTS = "1"
pytest -m integration
```

```bash
cd frontend
npm run build
npm run lint
npm run typecheck
npm test
```

## Seed data

Loaded on startup after migration:

- `docs/product/fasting_drink_product_brief.md`
- `docs/data/seed_ingredients.csv`
- `docs/scoring/ingredient_scoring_rubric.md`
- `docs/compliance/australia_claim_guardrails.md`

Dossiers follow `docs/reports/ingredient_dossier_template.md`.

## Canonical scoring

`0.25 / 0.20 / 0.15 / 0.15 / 0.10 / 0.10 / 0.05` — enforced in `app/scoring/weights.py` (`canonical_v1`)

The **evidence** dimension (25%) uses the Scientific Evidence Agent **overall grade** mapped heuristically (`evidence_score_from_grade`). It is **not** a bibliometric or retrieval-derived score. Phase 5–6 retrieval and evidence quality outputs are **screening context only** and do **not** change `total_score` or ranking order.

## Process recommendation (git + CI)

**Audit note (Phases 0–13):** A git repository was **not available** in the audit workspace, so change history was **unverified**. **Recommendation:** initialise git before further development and treat REG-V2 as mandatory merge gates. Do **not** assume CI exists until configured.

**Recommended checks on every change** (local or future CI — workflow not included in this repo unless explicitly added):

**Backend:**

```bash
cd backend
alembic upgrade head
pytest -v
```

**Frontend:**

```bash
cd frontend
npm run build
npm run lint
npm run typecheck
npm test
```

**Future CI should explicitly protect:**

- **REG-V2 Batch A** — golden `canonical_v1` (`total_score`, rank order, `/ranked` shape)
- **REG-V2 Batch B** — `evidence_score_v2` pure module rules
- **REG-V2 Batch C** — shadow preview guardrails (REG-V2-023–038)
- **REG-V2 Batch D** — export/claim guard module (REG-V2-039–064)
- **REG-V2 Batch E** — runtime export guard enforcement (REG-V2-065–088)
- **`/ranked` API** — no `evidence_v2_preview` / `evidence_score_v2` / shadow fields
- **No `evidence_score_v2` in ranking, persistence, formulas, dossiers, reports, exports, or claims**

See [PHASE_13_SIGNOFF.md](docs/build/PHASE_13_SIGNOFF.md) and [REG_V2_BATCH_C_PLAN.md](docs/testing/REG_V2_BATCH_C_PLAN.md).

### Before Phase 14 planning

1. Confirm Phase 13 docs are current (including evidence v2 status wording).
2. Confirm preview remains disabled by default.
3. Confirm `/ranked` has no v2 fields.
4. Confirm REG-V2 Batch A, B, and C pass.
5. Confirm **REG-V2 Batch D** (export/claim guard) tests are **planned** before any Phase 14 implementation.
6. Confirm no public or customer-facing claim uses `evidence_score_v2`.
7. Confirm git/CI plan is in place or explicitly acknowledged as unavailable.

## Limitations

- **Mock/demo agents** — `AGENT_MODE=mock` enforced; no real LLM
- **Retrieval** — PubMed and ClinicalTrials.gov adapters exist but are behind `RETRIEVAL_MODE=live_optional` (opt-in); default is `mock`. Retrieval enriches evidence agent output only and does **not** change scoring or ranking weights
- **Evidence quality (Phase 6)** — per-source quality assessments are attached to Scientific Evidence Agent output; **not wired to `total_score` or ranking** yet
- Mock retrieval citations are labelled `[MOCK/DEMO]`; do not use as bibliographic or clinical evidence
- No FSANZ/TGA live retrieval, consumer scraping, or pilot data loop yet
- Dashboard is mock/demo only — no pilot upload UI; `ENABLE_PILOT_UPLOAD=false` by default
- Consumer Insight and Pilot agents exist in the agent registry but are **not** in the Phase 1/2 active pipeline (dossier notes “not available” where relevant)
- Ranked dashboard page uses layout mock badge + site footer; for full evidence disclaimer copy see the **Evidence** page (`EvidenceSafetyBanner`)
- Compliance output is **risk screening only**

## Disclaimer

Outputs are **not medical, legal, or regulatory advice**. Professional FSANZ/TGA/legal review required before any market claims.

## How to continue development without losing the product vision

Every new phase must answer: *Which original agent or capability does this complete, and which finish line does it advance?*

1. Read [docs/product/PRODUCT_COMPLETION_ROADMAP.md](docs/product/PRODUCT_COMPLETION_ROADMAP.md) — current phase and next functional step.
2. Check [docs/product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md](docs/product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md) — what is still mock/stub.
3. Confirm scope against [docs/product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md](docs/product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md) — Internal Local MVP vs Internal Evidence MVP vs Production.
4. **Before coding:** complete the “before starting phase” checklist in [docs/product/PHASE_DECISION_LOG.md](docs/product/PHASE_DECISION_LOG.md).
5. **After coding:** run backend + frontend tests; add a row to the phase decision log.

Do **not** open a new guardrail-only phase unless it unlocks a real product capability (e.g. auth before staging). Prefer **Phase 19+** functional work: real retrieval → LLM summarisation → consumer insight → pilot loop → production path.

## Phase status

| Phase | Status |
|-------|--------|
| 0–1 | Signed off — [PHASE_0_1_SIGNOFF.md](docs/build/PHASE_0_1_SIGNOFF.md) |
| 2 | Signed off — [PHASE_2_SIGNOFF.md](docs/build/PHASE_2_SIGNOFF.md) |
| 3 | Signed off — dashboard — [PHASE_3_SIGNOFF.md](docs/build/PHASE_3_SIGNOFF.md) |
| 4 | Signed off — controlled retrieval — [PHASE_4.md](docs/build/PHASE_4.md) · [PHASE_4_SIGNOFF.md](docs/build/PHASE_4_SIGNOFF.md) |
| 5 | Signed off — evidence agent grounding — [PHASE_5.md](docs/build/PHASE_5.md) |
| 6 | Signed off — evidence quality (not in scoring) — [PHASE_6_SIGNOFF.md](docs/build/PHASE_6_SIGNOFF.md) |
| 7 | Signed off — dashboard evidence UI — [PHASE_7_SIGNOFF.md](docs/build/PHASE_7_SIGNOFF.md) |
| 8 Option A | Signed off — frontend tests & polish — [PHASE_8_OPTION_A.md](docs/build/PHASE_8_OPTION_A.md) · [PHASE_8_OPTION_A_SIGNOFF.md](docs/build/PHASE_8_OPTION_A_SIGNOFF.md) |
| 8 Option B | Signed off — evidence scoring **planning only** (historical; see evidence v2 status) — [PHASE_8_OPTION_B.md](docs/build/PHASE_8_OPTION_B.md) · [PHASE_8_OPTION_B_SIGNOFF.md](docs/build/PHASE_8_OPTION_B_SIGNOFF.md) |
| 9 | Signed off — P1 design resolutions (planning only) — [PHASE_9_SIGNOFF.md](docs/build/PHASE_9_SIGNOFF.md) · [PHASE_9_PLANNING.md](docs/build/PHASE_9_PLANNING.md) |
| 10 | Planning completed — implementation readiness — [PHASE_10_PLANNING.md](docs/build/PHASE_10_PLANNING.md) · [EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md](docs/design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md) |
| 11 | Golden baselines + REG-V2 Batch A — [PHASE_11_GOLDEN_BASELINES.md](docs/build/PHASE_11_GOLDEN_BASELINES.md) |
| 12 | Signed off — pure v2 module (not in canonical ranking) — [PHASE_12_EVIDENCE_V2_MODULE.md](docs/build/PHASE_12_EVIDENCE_V2_MODULE.md) · [PHASE_12_SIGNOFF.md](docs/build/PHASE_12_SIGNOFF.md) |
| 13 | Signed off — gated shadow preview API/UI — [PHASE_13_SIGNOFF.md](docs/build/PHASE_13_SIGNOFF.md) · [PHASE_13_IMPLEMENTATION.md](docs/build/PHASE_13_IMPLEMENTATION.md) · preview **internal, gated, shadow-only, non-ranking**; **`canonical_v1` active** |
| 14 | Signed off — guard foundation only (not wired to HTTP) — [PHASE_14_SIGNOFF.md](docs/build/PHASE_14_SIGNOFF.md) · [PHASE_14_IMPLEMENTATION.md](docs/build/PHASE_14_IMPLEMENTATION.md) · runtime enforcement **deferred** |
| 15 | Signed off — gated runtime guards — [PHASE_15_SIGNOFF.md](docs/build/PHASE_15_SIGNOFF.md) · [PHASE_15_IMPLEMENTATION.md](docs/build/PHASE_15_IMPLEMENTATION.md) · `ENABLE_EXPORT_CLAIM_GUARDS=false` default |
| 16 | Signed off — operational hardening (foundations) — [PHASE_16_SIGNOFF.md](docs/build/PHASE_16_SIGNOFF.md) · [PHASE_16_PLANNING.md](docs/build/PHASE_16_PLANNING.md) · CI + ops/security docs; **no auth/public deployment**; **no scoring/ranking changes** |
| 17 | Signed off — internal token auth foundations only — [PHASE_17_SIGNOFF.md](docs/build/PHASE_17_SIGNOFF.md) · [PHASE_17_PLANNING.md](docs/build/PHASE_17_PLANNING.md) · [PHASE_17_IMPLEMENTATION.md](docs/build/PHASE_17_IMPLEMENTATION.md) · `REQUIRE_AUTH=false` default; **no scoring/ranking changes** |
| 18 | Signed off — Internal Local MVP freeze (mock/heuristic R&D tool) — [PHASE_18_SIGNOFF.md](docs/build/PHASE_18_SIGNOFF.md) · [product control docs](docs/product/README.md) · **no code/scoring changes** |
| 19 | **Implementation complete** — Real Retrieval MVP — [PHASE_19_IMPLEMENTATION.md](docs/build/PHASE_19_IMPLEMENTATION.md) · [PHASE_19_PLANNING.md](docs/build/PHASE_19_PLANNING.md) · productized `live_optional` labelling; default `mock`; **no ranking/scoring changes** |
| 20+ | Not started — LLM evidence → consumer insight → pilot loop → production; see [PRODUCT_COMPLETION_ROADMAP.md](docs/product/PRODUCT_COMPLETION_ROADMAP.md) |

Phase 17 added internal-token auth foundations only. It did not implement OAuth/JWT/SSO or public deployment.

Phase 18 added product completion control docs and declared **Internal Local MVP complete** — mock/heuristic R&D tool only. Next: **Phase 19 audit/sign-off**, then Phase 20+ (LLM, consumer insight, pilot) per [PRODUCT_COMPLETION_ROADMAP.md](docs/product/PRODUCT_COMPLETION_ROADMAP.md).
