# Production Hardening Plan (Phase 16)

## Status

Planning only. No runtime changes in this phase.

## Purpose

Operational readiness so the system can be developed and eventually deployed internally more safely, while preserving all scientific/product invariants.

## Guardrails

This plan must not:

- change scoring/ranking behaviour
- enable v2 or experimental totals
- enable any LLM/scraping/pilot/vector DB paths
- change `/ranked` response shape

## 1) Environment separation plan

Maintain separate configuration for:

- Local (developer machine)
- Staging (internal validation)
- Production (internal deployment)

Required:

- Separate `.env` files per environment.
- Do not reuse production settings locally.
- All “risky” flags remain default-off unless explicitly enabled in staging with access control.

## 2) Environment variable validation (planning)

At application startup (future implementation):

- Validate boolean flags and known enumerations.
- Fail closed:
  - unknown values -> reject startup
  - risky combinations -> disable risky modes even if requested

Flag defaults that must be safe:

- `AGENT_MODE=mock`
- `RETRIEVAL_MODE=mock`
- `RETRIEVAL_TIMEOUT_SECONDS=15`
- `ENABLE_PILOT_UPLOAD=false`
- `ENABLE_EVIDENCE_V2_PREVIEW=false`
- `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=false`
- `ENABLE_EXPORT_CLAIM_GUARDS=false`
- `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`

## 3) CORS restrictions and trusted origins

Update CORS allowlist per environment:

- Local: only localhost ports used by dev.
- Staging/production:
  - explicitly list the trusted internal frontend origin(s)
  - avoid any wildcard origins (`*`) when internal endpoints are enabled

## 4) Auth/internal access assumptions (not implemented here)

Assume:

- No public deployment without authentication.
- Preview and export-like guard routes must be internal-only surfaces.

Until auth exists:

- Do not enable preview/export guards in any externally reachable deployment.
- Use network segmentation (VPN / private network) as a stopgap.

## 5) Secrets management

Must ensure:

- No credentials or secrets committed to git.
- Secrets are loaded from environment variables or a secret manager.

## 6) Logging & observability plan (planning only)

Future logging requirements:

- Startup log summarising safe-mode flags:
  - agent mode, retrieval mode, preview/guard enabled status
- Warning when:
  - evidence v2 preview is enabled
  - export/claim runtime guard is enabled
  - live retrieval is enabled (should be opt-in only)
- Audit records for export guard enforcement (422):
  - route name
  - guard classification codes (violation codes)
  - run_id (if available)

No sensitive data logging:

- do not log full claim text or full evidence dumps
- do not log user identifiers (future features)

## 7) Deployment readiness checklist (before enabling any internal flags)

Must complete:

1. CI gate completion (REG-V2 A/B/C/D/E)
2. Frontend build/lint/typecheck/test pass
3. Confirm all risky flags are default-off
4. Confirm auth/network restrictions are in place for any enabled preview/export guard surfaces
5. Confirm rollback plan exists

## 8) Rollback plan (planning only)

If runtime guard behaviour needs rollback:

- Set the relevant flags back to defaults:
  - `ENABLE_EXPORT_CLAIM_GUARDS=false`
  - `ENABLE_EVIDENCE_V2_PREVIEW=false`
- Redeploy the last known good artefact.

Rollback must not require:

- scoring/ranking changes
- migrations for v2/guard persistence

## 9) Compliance messaging and internal-only status

The system output is R&D/internally screened:

- export guards are not regulatory approval
- guard failures are not “customer-facing claim rejection”; they are internal compliance safety net triggers

Any future UI should clarify:

- internal-only
- not medical/legal/regulatory advice

