# Security Review Checklist (Phase 16)

## Status

Checklist only. Planning-stage guidance.

## Core principle

This system contains internal-only R&D surfaces. It must not be deployed publicly without authentication, network restrictions, and compliance review workflow.

## Checklist

### Access control

- [ ] No public deployment without authentication
- [ ] Internal-only endpoints are protected (preview + export-like routes)
- [ ] Network exposure restricted (internal subnet / VPN)
- [ ] 401/403 returned for unauthorized requests (future implementation)

### Configuration safety

- [ ] Safe defaults preserved:
  - `AGENT_MODE=mock`
  - `RETRIEVAL_MODE=mock`
  - `ENABLE_EVIDENCE_V2_PREVIEW=false`
  - `ENABLE_EXPORT_CLAIM_GUARDS=false`
  - `ENABLE_PILOT_UPLOAD=false`
- [ ] Startup logs warn when internal-only flags are enabled

### Data handling

- [ ] No secrets committed
- [ ] No evidence dumps or full claim text logged
- [ ] Export guard failures can be logged by violation code only (no full artefact text)

### CI and regression safety

- [ ] CI runs backend + frontend commands
- [ ] REG-V2 batches A/B/C/D/E enforced
- [ ] `/ranked` no-v2-field tests enforced
- [ ] Golden fixtures changes require explicit approval

### Compliance safety alignment

- [ ] Export guard is treated as safety net, not regulatory approval
- [ ] No customer-facing claims without human compliance review
- [ ] Mock/demo evidence not used as proof
- [ ] Registry/metadata not used as proof

