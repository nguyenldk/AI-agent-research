# Phase 16 — Production Hardening & Operational Readiness (Planning Only)

## Status

Planning baseline for Phase 16. **Implementation completed and signed off** — see [PHASE_16_SIGNOFF.md](PHASE_16_SIGNOFF.md).

This document remains the planning record; it does not replace the sign-off audit.

## Objective

Make the app safer to continue developing and to eventually deploy internally by improving:

- Git/change-control readiness (audit trail, golden fixture discipline)
- CI gates and release checks (REG-V2 correctness + invariants)
- Environment safety (safe defaults for mock-only operation)
- Internal access assumptions (auth, network exposure controls)
- Operational readiness (deployment readiness, rollback, observability plan)
- Compliance workflow (how “technical safety net” becomes human review)
- Security risk register (what is risky today vs what must be added before deployment)

## Phase 16 non-goals (hard boundary)

Phase 16 **must not** change:

- any scientific scoring / evidence scoring / ranking logic
- any `/ranked` response shape or behaviour
- any `evidence_score_v2` / preview integration
- any persistence of v2 or guard results
- any enablement defaults (defaults remain safe/off)
- any claim generation, auto-approval, LLM/scraping/pilot/vector DB integrations

All work in this phase is process + documentation + CI planning only.

## Phase 16 invariants (must stay true through implementation)

1. `canonical_v1` remains active and scoring/ranking does not change without explicit approval.
2. `total_score` remains unchanged.
3. ranking order remains unchanged.
4. `/ranked` remains unchanged and has no guard/v2 metadata.
5. disabled-mode preserves existing responses.
6. `evidence_score_v2` remains non-ranking and non-customer-facing.
7. preview endpoint remains unaffected by export guard flag.
8. v2 and guard results are not persisted.
9. guard enforcement remains deterministic: no LLM/retrieval/scraping/pilot/vector DB paths.

## 1) Git and change-control plan

### Process rules

- The repo should be initialised with git before further major work (if not already).
- After Phase 15 sign-off, create a **baseline commit** (e.g. `phase15-signedoff-baseline`).
- Every phase sign-off doc should be committed with the code/docs changes for that phase.
- Golden fixtures must not be changed without explicit sign-off in the same PR as the fixture update.
- If any change might affect canonical outputs (weights, ranking, or report text that triggers guard classifiers), it must require “special approval” and a documented sign-off.

### Recommended PR workflow

- Use feature branches and PR review for any change that could affect:
  - `canonical_v1` weights or scoring rubric logic
  - `/ranked` output keys
  - guard classifiers/pattern lists that influence pass/block decisions

### Canonical change protocol

- Any `canonical_v1` change requires:
  - re-capturing golden fixtures
  - passing REG-V2 Batch A
  - explicit sign-off update before merging.

### What to document alongside code

- Which invariants are protected in the PR (e.g. “`/ranked` unchanged”, “guard flags default off”).
- Test commands run and versions used (Python/Node).

## 2) CI gate plan (required gates)

### CI commands (must be executed)

Backend:

```text
cd backend
alembic upgrade head
pytest -v
```

Frontend:

```text
cd frontend
npm run build
npm run lint
npm run typecheck
npm test
```

### Mandatory CI protection matrix

CI must protect correctness with explicit gates aligned to REG-V2:

- REG-V2 Batch A: canonical_v1 golden tests
- REG-V2 Batch B: `evidence_score_v2` pure module tests
- REG-V2 Batch C: preview isolation tests (shadow only; ranking unchanged)
- REG-V2 Batch D: export/claim guard foundation tests
- REG-V2 Batch E: runtime export guard enforcement tests
- `/ranked` no-v2-field tests
- Disabled-mode compatibility tests for both preview and export guard flags

### Flag-specific jobs (must exist before enabling flags in any environment)

At minimum, CI should include additional jobs that run tests with safe flags enabled:

- Export guard enabled:
  - `ENABLE_EXPORT_CLAIM_GUARDS=true`
  - and ensure no preview/customer-facing v2 behaviour leaks
- Evidence preview enabled:
  - `ENABLE_EVIDENCE_V2_PREVIEW=true`
  - ensure ranking remains canonical_v1

All jobs must still exclude live retrieval/integration tests unless explicitly opted in via a CI variable (e.g. `RUN_LIVE_RETRIEVAL_TESTS=1`).

## 3) Environment safety plan

### Safe defaults (must remain safe)

- `AGENT_MODE=mock`
- `RETRIEVAL_MODE=mock`
- `RETRIEVAL_TIMEOUT_SECONDS=15`
- `ENABLE_PILOT_UPLOAD=false`
- `ENABLE_EVIDENCE_V2_PREVIEW=false`
- `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false`
- `ENABLE_EXPORT_CLAIM_GUARDS=false`
- `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000` (local dev)

### Local dev vs public deployment guidance

Local dev:

- It is acceptable for developers to temporarily toggle preview/guard flags in a dev environment **only if** the environment is not publicly reachable and developers understand the output remains internal/R&D.

Staging/production:

- Preview/export guard flags must be disabled by default.
- If internal-only validation UIs are required in staging, guard/preview enabling must be behind internal authentication and network restrictions (see Security section).

### “Never by default” list

- Any flag that increases customer-facing risk must remain off by default:
  - export guard runtime enablement in public environments
  - preview API/UI exposure in environments reachable by non-authenticated users

## 4) Auth/internal access plan (planning only)

Phase 16 planning defines the requirements, not the implementation.

### Required future guarantees before any non-local deployment

- No public deployment without authentication.
- Preview endpoint must be internal-only.
- Export guard enforcement routes (report/dossier/formulas guarded paths) must be internal/admin-only when enforcement is enabled.
- Report/dossier/formula endpoints are R&D outputs, not public marketing assets.

### Planned auth model (to implement later)

Possible future approaches (not implemented in Phase 16):

- API key for internal services
- Session auth (JWT or cookie-based) for dashboards
- IP allowlisting for internal networks

### Acceptance criteria before enabling in any shared environment

- Unauthenticated requests must return a 401/403 for preview and export-like routes when those surfaces are considered internal.
- A “deny by default” stance is required for anything that could be interpreted as customer-facing.

## 5) Deployment readiness plan

Before internal deployment:

### Environment separation

- Separate config for local, staging, production (separate env files).
- Never reuse production config for local dev.

### Explicit environment validation

- Validate all flags at startup with clear error messages.
- Fail closed: unknown/invalid flag values should prevent risky modes.

### CORS and frontend origins

- Limit `allow_origins` to the trusted frontend origins for that environment.
- Avoid “*” origins for any environment where internal endpoints exist.

### Secrets management

- Ensure no secrets are committed (no API keys, no credentials).
- Use environment variables / secret store.

### Dependencies review

- Lock dependency versions for reproducibility.
- Confirm no new scraping / retrieval / vector DB dependencies are introduced.

### Error logging + rollback plan (planning only)

- Rollback is expected to be config-only:
  - return to `ENABLE_* = false` defaults
  - redeploy previous build artefact

## 6) Observability/logging plan (planning only)

Do not implement in Phase 16; plan required logging:

- Startup log line summarising safe-mode flags:
  - agent mode, retrieval mode, preview/guard enabled status
- If preview/export guards are enabled:
  - log warning “internal-only, deterministic checks”
- Audit log for export guard 422 events:
  - record route, run_id, and guard classification codes
  - do not store full user/customer artefacts
- Do not log:
  - full evidence dumps
  - full claim text
  - personally identifying user information (future feature)

## 7) Compliance review workflow (planning only)

Guardrails are a technical safety net; they are **not** regulatory approval.

Required workflow before any customer-facing copy is emitted (future phases):

1. Tech validation:
   - run guard validation (export/claim guard)
   - ensure no v2 leakage and no prohibited/unsafe language exists
2. Human compliance review:
   - map outputs to Australian food-claim boundaries
   - rewrite content into compliant “food-style / general wellness” phrasing
3. Approvals must be independent of evidence_score_v2:
   - `externally_approved` remains always false in guard results

## 8) Security risk register (summary)

The following risks are considered during Phase 16 implementation planning.

| Risk | Severity | Current mitigation | Required future mitigation | Blocks deployment? |
|------|----------|---------------------|-----------------------------|---------------------|
| No auth for preview/export routes | High | Flags default off; local dev assumption | Require auth + deny by default | Yes |
| Preview endpoint exposure | High | Frontend copy labels internal-only | Auth + network restrictions; 403 for unauthorized | Yes |
| Export guard route exposure (if enabled) | High | Default off | Auth + internal-only routing; explicit audit trails | Yes |
| Accidental v2/ranking leakage | Medium/High | REG-V2 gates + `/ranked` no-v2 tests | CI keeps gates; code reviews for guard pattern list changes | Possibly |
| Live retrieval/scraping/vector DB accidental enable | High | retrieval default mock; live integration marker | Deployment config must pin safe modes; CI checks | Yes |
| Pattern list maintenance drift | Medium | Deterministic guard tests exist | Periodic compliance review + PR review | No |
| Missing CI / golden regression | High | CI planning gates required | CI workflow required before enabling in staging | Yes |
| No git/change-control trail | Medium | none | baseline commit + signed-off docs per phase | No (but audit risk) |
| MASTER_BUILD_PROMPT misuse risk | Medium | warning banner used | Ensure future agents do not request Phase 16+ features automatically | No |

## 9) Sign-off criteria for Phase 16 implementation

Before Phase 16 implementation can be signed off:

- Backend tests pass (full suite)
- Frontend tests pass
- REG-V2 Batch A/B/C/D/E pass in CI
- CI gate plan exists (or workflows exist and pass in a test run)
- README flag table matches actual defaults
- Deployment blockers documented (auth limitations, config validation)
- No scoring/ranking behaviour changes
- `/ranked` unchanged and no guard/v2 metadata

## Next allowed phase

Phase 16 implementation should likely focus on:

- CI workflows and release gates
- internal auth / access control wiring
- startup safety logging

without changing scientific logic or product outputs.

## Respecting the MASTER_BUILD_PROMPT banner

Any automation must follow the historical banner: do not advance phases implicitly, and do not add customer-facing claim approval or scientific output changes without explicit signed-off scopes.

