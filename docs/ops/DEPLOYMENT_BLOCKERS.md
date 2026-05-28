# Deployment Blockers (Phase 16)

## Status

Living document. Planning only.

## Purpose

Make internal deployment constraints explicit and prevent accidental public exposure of R&D endpoints.

## Blocking items (must be addressed before any non-local deployment)

### P0 — Must resolve

- **Authentication not implemented**: do not deploy to any network reachable by untrusted users.
- **Internal-only surfaces exist**:
  - Evidence v2 preview endpoint
  - Report/dossier/formula endpoints (R&D outputs)
  - Export guard enforcement can block content if enabled

### P1 — Must document and mitigate

- CORS origin allowlist must be environment-specific.
- Secrets management must be external (no secrets committed).
- CI must be running and passing in the target environment (REG-V2 A/B/C/D/E).

## Non-blocking items (must be tracked)

- Observability/audit logging plan for export-guard 422 events (without leaking content).
- Dependency vulnerability scanning (future).
- Formal compliance review process (human review workflow).

## Explicit policy

- No “customer-facing” deployment without auth + compliance workflow.
- Guard passes do not equal regulatory approval.
- `evidence_score_v2` is never regulatory approval and must remain internal-only.

