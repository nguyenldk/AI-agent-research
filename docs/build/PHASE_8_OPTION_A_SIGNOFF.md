# Phase 8 Option A Sign-Off

## Objective

Improve dashboard **reliability, navigation consistency, safety copy, and regression protection** via automated frontend tests and low-risk UI polish. This phase is UI quality and test coverage only — no scoring, ranking, retrieval execution, or agent logic changes.

Reference: [PHASE_8_OPTION_A.md](PHASE_8_OPTION_A.md)

## Implementation summary

- Added **Vitest + React Testing Library + jsdom** test infrastructure (`npm test`)
- Added **23 frontend tests** across home, runs, navigation, safety banners, claim badges, evidence view, and evidence page API wrapper
- Extracted **`EvidenceRunView`** for testability and clearer evidence page structure
- Applied low-risk UX polish: Overview nav label, Evidence link on runs list, not-scoring notices, table accessibility, CSS utilities for wrapping/mono text
- **No backend changes**

## Audit result

**PASS** — Phase 8 Option A signed off.

| Severity | Count |
|----------|-------|
| P0 | 0 |
| P1 | 0 |
| P2 | 6 (carried forward — see below) |

## Frontend test summary

| Metric | Result |
|--------|--------|
| Framework | Vitest + React Testing Library + jsdom |
| Command | `npm test` (`vitest run`) |
| Test files | 8 |
| Tests | **23/23 passed** |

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

Frontend tests mock the API client — no live backend or retrieval calls during test runs.

## Backend regression summary

| Command | Result |
|---------|--------|
| `alembic upgrade head` | OK |
| `pytest -v` | **75 passed**, 1 deselected |

Backend logic, agents, retrieval, and scoring modules were **not modified** in Phase 8 Option A.

## UI/UX polish summary

- Run sub-nav: **Overview** label (was “Run result”)
- Runs list: **Evidence** link for latest run
- Evidence page: extracted view component, confidence formatting, table `scope` headers
- Explicit **not used for canonical_v1 scoring or rank order** notice on quality section
- CSS: `.evidence-muted`, `.mono-cell`, `.wrap-cell`, badge inline styles
- Consistent use of `EvidenceSafetyBanner` / `ClaimSafetyBadge` on evidence surfaces

## Critical invariants confirmed

| Invariant | Status |
|-----------|--------|
| `canonical_v1` scoring weights unchanged | Confirmed |
| `total_score` calculation unchanged | Confirmed |
| Ranking order unchanged | Confirmed |
| Evidence quality **not** wired to scoring | Confirmed |
| Backend agent logic unchanged | Confirmed |
| Backend retrieval logic unchanged | Confirmed |
| No real LLM calls added | Confirmed |
| No scraping added | Confirmed |
| No pilot loop added | Confirmed |
| Mock/demo and metadata-only warnings preserved | Confirmed |
| Evidence UI remains read-only (no retrieval triggers from dashboard) | Confirmed |

## Known P2 issues (carried forward)

| ID | Issue | Notes |
|----|-------|-------|
| P8-AUD-001 | No Playwright E2E against live API | Vitest component tests only; deferred |
| P8-AUD-002 | No live backend UI smoke in audit | Manual smoke optional; not blocking sign-off |
| P8-AUD-003 | Home page “Out of scope (Phase 3)” heading outdated | Cosmetic copy only; evidence is in scope since Phase 7 |
| P8-AUD-004 | No `PHASE_8_OPTION_A_SIGNOFF.md` before this task | Resolved by this document |
| P8-AUD-005 | Vitest CJS Node API deprecation warning | Non-blocking; upgrade path when Vitest/Next toolchain moves to ESM |
| P8-AUD-006 | Ranked / formulas / dossiers / report pages not yet tested | Future test expansion; not required for Option A scope |

## Phase 8 Option B

**Not started.** Evidence-informed scoring proposal remains out of scope until explicitly approved.

## Phase 9

**Not started.**

---

*Signed off after audit PASS. No backend or scoring changes in this phase.*
