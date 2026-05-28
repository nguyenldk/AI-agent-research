# Internal Access and Authentication Plan (Phase 16)

## Status

Planning only. No auth implementation in this phase.

## Purpose

Define future requirements to prevent accidental public exposure of internal-only surfaces:

- evidence v2 preview endpoint (`/api/runs/{run_id}/evidence-v2-preview`)
- export/claim guard enforcement on report/dossier/formula routes (when enabled)

## Current assumption (Phase 16)

At the time of Phase 16 planning, the system has limited/no authentication and relies on safe defaults.

Therefore:

- **Do not enable internal-only flags** in any externally reachable environment without auth/network controls.

## 1) Required future guarantees (acceptance criteria)

When Phase 16+ auth is implemented:

1. Unauthenticated users must not be able to access:
   - evidence v2 preview endpoint
   - any export/claim guard enforcement surfaces (when enabled)
2. Access should return:
   - 401/403 (unauthenticated/forbidden)
   - not a “success with internal metadata” response
3. Guards and preview must remain internal-only:
   - UI copy must not imply marketing/legal approval

## 2) Threat model and risk register linkage

Primary threats:

- Public user triggers export/claim guards and copies unsafe content
- Public user accesses evidence-v2 preview and interprets it as proof
- Accidental enablement of risky flags in production-like environments

This plan should be consistent with the security risk register in `docs/build/PHASE_16_PLANNING.md`.

## 3) Auth model options (implementation choices for later phases)

Not implemented here, but candidate approaches:

- API key for internal services:
  - simplest for local/internal dashboards
  - rotate keys via secret store
- Session/JWT for the dashboard:
  - more user-friendly internal access
  - allows future audit trails per user
- Network allowlisting:
  - allow only internal subnets/VPN
  - works as defense-in-depth with auth

## 4) “Flag enablement requires auth” policy

Operational rule:

- Any environment where internal endpoints might be reachable must enforce auth before enabling:
  - `ENABLE_EVIDENCE_V2_PREVIEW=true`
  - `ENABLE_EXPORT_CLAIM_GUARDS=true`

Until auth exists:

- keep both flags false in any public-facing deployment
- use deployment configuration to ensure API host is not exposed publicly

## 5) Security checklist (planning)

Before enabling any internal-only flag in staging/production:

- [ ] API host is restricted to internal network (VPN/private subnet)
- [ ] Auth is enabled (401/403 for unauthorized)
- [ ] CORS allowlist restricts trusted frontend origins only
- [ ] No secrets committed
- [ ] Logging does not contain full evidence/claims
- [ ] Alerting exists for unusual 422 rates (export guard failures)

