# Phase 18 Sign-Off — Internal Local MVP freeze

## Purpose

Sign off Phase 18: restore **product direction** and declare the current application an **Internal Local MVP** — a mock/heuristic internal R&D tool, not a clinical or commercial decision system.

## Scope

- Product completion control documentation
- Truth-in-labelling audit (no new features)
- README pointers to single source of truth

**No** scoring, ranking, API, database, or agent behaviour changes.

## Product control docs created

| Document | Role |
|----------|------|
| [docs/product/README.md](../product/README.md) | Index |
| [docs/product/PRODUCT_COMPLETION_ROADMAP.md](../product/PRODUCT_COMPLETION_ROADMAP.md) | Vision → finish lines → phase sequence |
| [docs/product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md](../product/ORIGINAL_PLAN_TRACEABILITY_MATRIX.md) | Capability traceability |
| [docs/product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md](../product/FUNCTIONAL_APP_DEFINITION_OF_DONE.md) | MVP / Evidence MVP / Production criteria |
| [docs/product/PHASE_DECISION_LOG.md](../product/PHASE_DECISION_LOG.md) | Decisions + mandatory workflow |

## Phase 18 audit summary

| Check | Status |
|-------|--------|
| Backend tests | **193 passed**, 1 skipped, 1 deselected |
| Frontend tests | **29 passed**; build, lint, typecheck OK |
| Phase 17 sign-off | Present |
| Mock/demo labelling | UI + README |
| 10 agents accounted | 8 active mock, 2 stub deferred |
| Guards/auth/preview default-off | Verified |
| No production deployment claim | Verified |
| Next functional phases documented | Phase 19–23+ in roadmap |

## Internal Local MVP declaration

**INTERNAL LOCAL MVP COMPLETE — mock/heuristic R&D tool only.**

### What this means

- You can run Phase 1 and Phase 2 locally and browse results in the dashboard.
- Rankings use **canonical_v1** heuristics — not clinical evidence strength.
- Scientific sources may be mock unless `RETRIEVAL_MODE=live_optional` is enabled.
- **Do not** use outputs for regulatory submissions, marketing claims, or investment decisions.

### What this does not mean

- Not Internal Evidence MVP (real retrieval not default product path)
- Not Production Product (no deployment, no OAuth, no compliance workflow product)

## Explicit invariants (unchanged)

- `canonical_v1` active
- `total_score` and ranking unchanged
- `/ranked` shape unchanged
- `evidence_score_v2` shadow-only, default-off preview
- Export guards default-off
- Auth default-off locally (Phase 17 foundations available when enabled)

## Known notes

- Live retrieval **code exists** but is opt-in — Phase 19 should productize, not rebuild.
- CI workflows exist; confirm green on your GitHub remote.
- Shared internal token auth is prototype-grade (Phase 17).

## Remaining risks

- Stakeholders may misread ranked scores as “real” without reading disclaimers — mitigated by product docs and UI mock banners.
- Deferred Consumer/Pilot agents may be assumed to exist — documented in traceability matrix.

## Final sign-off statement

Phase 18 **PASS**. The project has a clear finish line, honest labelling, and a functional-path roadmap. Development should proceed with **Phase 19 (Real Retrieval MVP)** planning/implementation — not additional guardrail-only phases.

## Next allowed work

- **Phase 19 planning/implementation** — real retrieval as default internal path (no ranking change)
- Do **not** implement Phase 19 in the same change set as Phase 18 sign-off unless explicitly requested
