# Phase 8 Option A — Dashboard Polish & Frontend Tests

## Purpose

Improve dashboard **reliability, navigation consistency, safety copy, and regression protection** via automated frontend tests. This is a UI quality phase only — no scoring, ranking, retrieval, or agent logic changes.

**Phase 8 Option B** (evidence-informed scoring proposal) is **not started**.

## Test framework

**Vitest + React Testing Library + jsdom**

Chosen because:
- Fast component-level tests without a running backend
- Easy API mocking via `vi.mock`
- Minimal setup vs Playwright (no browser/dev-server dependency for CI)
- Covers banners, navigation, evidence view, and error states directly

Playwright route smoke tests deferred — can be added later if E2E against live API is needed.

## Frontend tests added

| Test file | Coverage |
|-----------|----------|
| `tests/home.test.tsx` | Home overview renders |
| `tests/runs-page.test.tsx` | Phase 1 / Phase 2 start buttons |
| `tests/RunSubNav.test.tsx` | Overview, Evidence, Phase 2 nav links |
| `tests/EvidenceSafetyBanner.test.tsx` | Mock/demo + disclaimer copy |
| `tests/ClaimSafetyBadge.test.tsx` | Claim safety labels + warnings |
| `tests/EvidenceRunView.test.tsx` | Sources, observations, quality, empty states, not-scoring notice |
| `tests/EvidencePage.test.tsx` | API load + error state (mocked) |
| `tests/evidenceUx.test.ts` | UX helper warnings |

## Dashboard polish

- Extracted `EvidenceRunView` for testability and clearer structure
- Run sub-nav: **Overview** label (was “Run result”)
- Runs page: **Evidence** link for latest run (Phase 1 and Phase 2)
- Evidence page: clearer error copy, confidence formatting, accessibility `scope` on tables
- Explicit **not used for scoring/ranking** notice on quality section
- CSS: `wrap-cell`, `mono-cell`, muted text utilities

## Deliberately unchanged

- `canonical_v1` weights and `total_score` formula
- Ranking order and backend agents
- Retrieval execution (UI remains read-only)
- Evidence quality → scoring integration (Option B)

## How to run frontend tests

```powershell
cd frontend
npm install
npm test
```

Also run before release:

```powershell
npm run build
npm run lint
npm run typecheck
```

## Known limitations

- No Playwright E2E against live backend
- No visual snapshot tests
- Home page Phase 3 “Out of scope” copy not updated to Phase 7 (cosmetic only)

## Phase 9

Not started.
