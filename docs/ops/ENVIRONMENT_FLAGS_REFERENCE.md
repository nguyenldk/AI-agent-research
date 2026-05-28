# Environment Flags Reference (Phase 16)

## Status

Documentation only.

## Safe defaults (must remain the defaults)

| Flag | Default | Meaning | Safety note |
|------|---------|---------|-------------|
| `AGENT_MODE` | `mock` | Only mock agents supported | Any non-mock should be rejected |
| `RETRIEVAL_MODE` | `mock` | Retrieval adapters exist but are opt-in | Avoid live retrieval in shared environments |
| `RETRIEVAL_TIMEOUT_SECONDS` | `15` | Timeout for `live_optional` retrieval | Operational control only |
| `ENABLE_PILOT_UPLOAD` | `false` | Pilot upload route | Must remain off by default |
| `ENABLE_EVIDENCE_V2_PREVIEW` | `false` | Backend gates `/evidence-v2-preview` | Internal-only; requires access controls before enabling |
| `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | `false` | Frontend shows internal preview panel | UI-only; still internal |
| `ENABLE_EXPORT_CLAIM_GUARDS` | `false` | Backend runtime guard enforcement | Internal-only if enabled; can return 422 |
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | Frontend → backend | Local dev default |

## Operational warnings (recommended future logging)

If any of these are enabled in a shared environment, log a warning at startup:

- `ENABLE_EVIDENCE_V2_PREVIEW=true`
- `ENABLE_EXPORT_CLAIM_GUARDS=true`
- `RETRIEVAL_MODE=live_optional`

## “Never by default” list

Flags that must never ship as default-on:

- `ENABLE_EVIDENCE_V2_PREVIEW`
- `ENABLE_EXPORT_CLAIM_GUARDS`
- `ENABLE_PILOT_UPLOAD`
- `RETRIEVAL_MODE=live_optional`

