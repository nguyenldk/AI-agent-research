# Release Checklist (Phase 16)

## Status

Checklist only. Not a sign-off document.

## Purpose

Provide a repeatable “merge/release readiness” checklist that preserves:

- `canonical_v1` scoring/ranking invariants
- `/ranked` response shape invariants
- evidence v2 preview isolation
- export/claim guard default-off safety

## Pre-merge checklist

### Git/change control

- [ ] PR reviewed (at least 1 reviewer) for any non-trivial change
- [ ] Phase document updates included when a phase boundary is crossed
- [ ] Golden fixtures unchanged unless explicitly approved and documented

### Backend checks

- [ ] `cd backend && alembic upgrade head`
- [ ] `cd backend && pytest -v`
- [ ] Confirm REG-V2 A/B/C/D/E tests executed and green

### Frontend checks

- [ ] `cd frontend && npm run build`
- [ ] `cd frontend && npm run lint`
- [ ] `cd frontend && npm run typecheck`
- [ ] `cd frontend && npm test`

### Invariant confirmation (manual spot-check)

- [ ] `/ranked` has no v2/preview/guard metadata
- [ ] `ENABLE_EVIDENCE_V2_PREVIEW` default remains false
- [ ] `ENABLE_EXPORT_CLAIM_GUARDS` default remains false
- [ ] No new persistence for v2 or guard results
- [ ] No LLM/scraping/pilot/vector DB introduced

## Deployment readiness checklist (internal-only)

Before any non-local deployment:

- [ ] Authentication plan acknowledged (no public deployment without auth)
- [ ] Network exposure restricted (internal-only routing/VPN)
- [ ] CORS allowlist matches trusted origins
- [ ] Flags are safe by default in that environment
- [ ] Rollback plan exists (config-only rollback is possible)

