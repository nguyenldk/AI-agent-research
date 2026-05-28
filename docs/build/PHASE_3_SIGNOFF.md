# Phase 3 Sign-Off

## 1. Sign-off date

**23 May 2026** — clean sign-off after dashboard implementation, conditional audit polish (section-level `MockBanner` on run detail ranked preview), and manual browser smoke test.

## 2. Approved Phase 3 scope

Mock-mode **Next.js dashboard** connected to the existing FastAPI backend. No new backend pipeline, scoring, database models, or agent behaviour.

**In scope**

- Home / project overview
- Start Phase 1 run (`POST /api/runs`)
- Start Phase 2 run (`POST /api/runs/phase2`)
- View latest run result (`GET /api/runs/{id}` + browser `localStorage`)
- View ranked ingredients, formula concepts, dossier list, single dossier Markdown, research report Markdown
- UI: cards, tables, buttons, loading/error/empty states, mock badges, copyable `run_id`, disclaimer footer
- `[MOCK/DEMO OUTPUT]` and “not medical, legal, or regulatory advice” on AI output views

**Out of scope**

- Real LLM, external retrieval (PubMed, ClinicalTrials.gov, FSANZ/TGA live), consumer scraping
- Pilot upload loop, auth, payments, deployment automation

## 3. Completed features

- Next.js 15 App Router dashboard (`frontend/`)
- Central API client (`lib/api.ts`) with `NEXT_PUBLIC_API_BASE_URL`
- Routes: `/`, `/runs`, `/runs/[runId]`, `/runs/[runId]/ranked|formulas|dossiers|report`, `/runs/[runId]/dossiers/[ingredientId]`
- Reusable components: `MockBanner`, `DisclaimerFooter`, `RunIdCopy`, loading/error/empty states
- Backend CORS for `http://localhost:3000` and `http://127.0.0.1:3000`
- Sign-off polish: `MockBanner` immediately above top-ranked preview table on run detail page

## 4. Manual browser smoke test (23 May 2026)

Environment: backend on `127.0.0.1:8000`, frontend `npm run dev` on `localhost:3000`.

| Step | Result |
|------|--------|
| Open dashboard (`/`) | Pass — mock banner + disclaimer footer |
| `/runs` — Backend health | Pass — OK |
| Start Phase 2 run | Pass — completed, `run_id` shown |
| View run result | Pass — 8 agents; **MockBanner above ranked preview table** |
| Ranked ingredients | Pass — table + mock banner + disclaimer |
| Formula concepts | Pass — variants + MOCK badge |
| Dossier list | Pass — 5 dossiers, previews show mock notice |
| Single dossier (`sodium_chloride`) | Pass — Markdown + MOCK badge + banners |
| Research report | Pass — Markdown + mock/disclaimer |

## 5. Test results

**Backend**

```text
pytest -v  →  33 passed, 0 failed
```

**Frontend (sign-off verification)**

```text
npm run build     →  OK
npm run lint      →  OK (no warnings/errors)
npm run typecheck →  OK
```

No `npm test` script (frontend automated tests deferred to Phase 4).

## 6. Confirmed boundaries

| Boundary | Status |
|----------|--------|
| `AGENT_MODE=mock` only | Unchanged |
| No real LLM / retrieval / scraping | Confirmed |
| No pilot loop UI | Confirmed |
| No auth / deployment | Confirmed |
| Pipeline / scoring / DB / Alembic / agents | **Not modified in Phase 3** (except CORS in `main.py`) |

## 7. Known limitations (deferred)

- Latest run stored in browser `localStorage` only
- Dossiers capped at top 5 (backend)
- Markdown shown as preformatted text (no rich renderer)
- No frontend unit/E2E test suite yet
- Home overview uses inline mock banner markup (equivalent text to `MockBanner`)

---

*Phase 4 must not begin until Phase 4 scope is explicitly approved.*
