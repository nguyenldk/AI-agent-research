# Fasting Drink Research Dashboard (Phase 3)

Next.js UI for the mock-mode FastAPI backend.

## Setup

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Default API URL: `http://127.0.0.1:8000` (`NEXT_PUBLIC_API_BASE_URL`).

Start the backend first (`cd backend && uvicorn app.main:app --reload --app-dir .`).

## Scripts

| Command | Purpose |
|---------|---------|
| `npm run dev` | Dev server at http://localhost:3000 |
| `npm run build` | Production build |
| `npm run lint` | ESLint |
| `npm run typecheck` | TypeScript check |

## Routes

- `/` — Project overview
- `/runs` — Start Phase 1/2, latest run
- `/runs/{id}` — Run summary
- `/runs/{id}/ranked` — Ranked ingredients (Phase 2)
- `/runs/{id}/formulas` — Formula concepts (Phase 2)
- `/runs/{id}/dossiers` — Dossier list (Phase 2)
- `/runs/{id}/dossiers/{ingredientId}` — Single dossier Markdown
- `/runs/{id}/report` — Research report Markdown

All AI output views show **[MOCK/DEMO OUTPUT]** and a disclaimer footer.
