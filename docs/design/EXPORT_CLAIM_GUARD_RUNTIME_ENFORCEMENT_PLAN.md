# Export/Claim Guard — Runtime Enforcement Plan (Phase 15 Design)

**Version:** 1.0 (planning)  
**Status:** Planning only · **Not implemented**  
**Parent:** [PHASE_15_PLANNING.md](../build/PHASE_15_PLANNING.md)  
**Prerequisite:** [PHASE_14_SIGNOFF.md](../build/PHASE_14_SIGNOFF.md) · [EXPORT_CLAIM_GUARD_PLAN.md](EXPORT_CLAIM_GUARD_PLAN.md)  
**Tests:** [REG_V2_BATCH_E_PLAN.md](../testing/REG_V2_BATCH_E_PLAN.md)  
**Guard module:** `backend/app/compliance/export_claim_guard.py`  
**Compliance source:** [australia_claim_guardrails.md](../compliance/australia_claim_guardrails.md)

Respect [MASTER_BUILD_PROMPT.md](../build/MASTER_BUILD_PROMPT.md) historical banner: do not wire v2 into ranking, claims, or customer-facing approval.

---

## 1. Runtime enforcement principle

| Rule ID | Rule |
|---------|------|
| RE-01 | Guards are **disabled by default** (`ENABLE_EXPORT_CLAIM_GUARDS=false`). |
| RE-02 | Runtime enforcement is **opt-in only** — no guard calls in request path when flag false. |
| RE-03 | When disabled, HTTP responses for all routes match **pre–Phase 15** behaviour (status, body, headers). |
| RE-04 | When enabled, only **export-like** routes run `validate_customer_facing_artifact()` (or `guard_export_claims()` for formula claims). |
| RE-05 | Guard failures are **visible** — structured **422** with violation list; **no silent redaction** of unsafe text. |
| RE-06 | Guards **must not** alter `canonical_v1`, `total_score`, ranking, `/ranked`, or pipeline execution. |
| RE-07 | Guards **must not** read or mutate DB rows; validation is on **response payload** at serve time. |
| RE-08 | `evidence-v2-preview` endpoint and panel remain **independent** of export guard flag. |
| RE-09 | `externally_approved` remains **always false** — guards never auto-approve claims. |
| RE-10 | No LLM, live retrieval, scraping, pilot upload, or vector DB in enforcement path. |

### 1.1 Enforcement vs foundation (Phase 14)

| Layer | Phase 14 | Phase 15 |
|-------|----------|----------|
| Pure functions | Implemented | Reused unchanged |
| HTTP routes | Not wired | Wired **when flag true** |
| Default behaviour | Unchanged | Still unchanged (flag false) |

---

## 2. Routes and artefacts evaluation

### 2.1 Summary matrix

| Route / artefact | Current behaviour | Internal vs customer-facing risk | Guard risk | Phase 15 guard? | Pass (flag on) | Block | Review required |
|------------------|-------------------|----------------------------------|------------|-----------------|----------------|-------|-----------------|
| `GET .../report` | Markdown `text/markdown`; `[MOCK/DEMO]` | R&D dashboard today; **high** if copied externally | **High** | **Yes** | 200 + same body; optional guard headers | **422** | **422** (not approved) |
| `GET .../dossiers/{id}` | Markdown body | Same | **High** | **Yes** | 200 + same body | **422** | **422** |
| `GET .../formulas` | JSON `formulas[]` with `suggested_claims` | Same | **High** | **Yes** | 200 + same JSON | **422** | **422** |
| `GET .../dossiers` | List + 200-char preview | Low (no full claims) | Low | **No** | Unchanged | — | — |
| `GET .../ranked` | JSON ranked table | Internal; canonical only | Medium (v2 leak) | **No** (Batch A/C) | Unchanged | — | — |
| `GET .../evidence-v2-preview` | Gated JSON preview | Internal only | N/A | **No** | Unchanged | — | — |
| `GET .../agents/{name}` | Agent JSON | Internal | Medium | **No** | Unchanged | — | — |
| Future `GET .../export` / PDF / CSV | Not implemented | Customer-facing | **High** | **Plan only** | Same helper | **422** | **422** |
| Future claim-generation API | Not implemented | Customer-facing | **High** | **Out of scope** | — | — | — |

### 2.2 Per-route detail

#### `GET /api/runs/{run_id}/report`

- **Current:** Returns persisted or agent-generated research report markdown (`phase2.py`).
- **Status:** Internal R&D surface with mock disclaimers; treat as **export-like** because full text can be copied off-platform.
- **Validation:** `validate_customer_facing_artifact(markdown, require_australian_disclaimer=True)`.
- **Blocked:** `result.blocked` or `prohibited_customer` / hard violations → **422**.
- **Review:** `result.review_required` (e.g. `unsafe_therapeutic_claim`) → **422** with `export_guard_review_required=true` (not pass-with-approval).

#### `GET /api/runs/{run_id}/dossiers/{ingredient_id}`

- **Current:** Single dossier markdown.
- **Validation:** Same as report.
- **Pass:** Must retain existing mock/compliance disclaimer strings (Batch D REG-V2-044); guard verifies, does not strip.

#### `GET /api/runs/{run_id}/formulas`

- **Current:** JSON array of formula objects.
- **Validation:** For each formula: concatenate `suggested_claims`, `rationale`, `variant_name` into `ExportArtifact` or call `guard_export_claims` per formula; **block entire response** if any formula fails (simplest, conservative).
- **Alternative (defer):** Per-formula warnings in metadata — **not recommended** for Phase 15 (shape change).

#### `GET /api/runs/{run_id}/dossiers` (list)

- **Current:** `markdown_preview` truncated to 200 chars.
- **Phase 15:** **Do not guard** — avoids breaking list contract; previews are not sufficient for claim substantiation export.

#### `/ranked`, preview, agents

- Explicitly **excluded** — REG-V2-073, REG-V2-077.

---

## 3. Config and behaviour plan

### 3.1 Environment variable

```text
ENABLE_EXPORT_CLAIM_GUARDS=false   # default — required in .env.example
```

| `enable_export_claim_guards` | Behaviour |
|------------------------------|-----------|
| `false` (default) | No guard import side effects in hot path; routes return current responses |
| `true` | Export-like routes validate before response; failures → 422 |

Parser: same boolean pattern as `enable_evidence_v2_preview` (`true`/`1`/`yes`/`on`).

### 3.2 Option analysis (normative)

| Option | Description | Verdict |
|--------|-------------|---------|
| **A** | Add guard metadata on 200 responses; never block | Insufficient for Phase 15 objective |
| **B** | Block only new `/export/download` routes | Insufficient until those routes exist |
| **C** | Block export-like report/dossier/formula when flag on | **Selected** |

**Hybrid note:** When Phase 16 adds `GET .../export/report.pdf`, use the **same** enforcement helper as Option B routes.

### 3.3 Implementation flow (future)

```text
Request → phase2 route handler → load artefact (existing)
         → if not settings.enable_export_claim_guards: return as today
         → else: result = validate_customer_facing_artifact(...)
         → if result.blocked or result.review_required: raise HTTP 422 (structured)
         → else: return artefact (+ optional pass headers)
```

**No** `db.commit()` in guard path. **No** re-run of pipeline.

---

## 4. Response shape plan (enabled mode only)

### 4.1 When flag is false

- **No** new JSON fields.
- **No** new required headers.
- **No** blocking.

### 4.2 When flag is true — success (pass)

**Markdown routes (`report`, `dossier`):**

- Body: **unchanged** markdown string.
- Optional response headers (recommended minimal change):

| Header | Value |
|--------|-------|
| `X-Export-Guard-Enabled` | `true` |
| `X-Export-Guard-Passed` | `true` |
| `X-Export-Guard-Blocked` | `false` |
| `X-Export-Guard-Review-Required` | `false` |
| `X-Customer-Facing-Allowed` | `true` only when `GuardResult.customer_facing_allowed` |

**Do not** add `evidence_score_v2` or preview fields to headers or body.

**Formulas JSON route:**

- Body: **unchanged** JSON structure (prefer headers on pass, same as markdown).

### 4.3 When flag is true — failure (block or review)

**HTTP 422** with JSON body (FastAPI `HTTPException` detail or structured model):

```json
{
  "detail": "Export claim guard blocked this artefact.",
  "export_guard_enabled": true,
  "export_guard_passed": false,
  "export_guard_blocked": true,
  "export_guard_review_required": true,
  "export_guard_violations": [
    {
      "code": "prohibited_claim",
      "message": "Prohibited claim language detected.",
      "severity": "error",
      "matched_text": "treats diabetes"
    }
  ],
  "export_guard_warnings": [],
  "customer_facing_allowed": false
}
```

| Condition | `export_guard_blocked` | `export_guard_review_required` | HTTP |
|-----------|------------------------|--------------------------------|------|
| Prohibited / hard block | `true` | `false` or `true` | **422** |
| Unsafe therapeutic | `false` or `true` | `true` | **422** |
| v2 leakage / mock-as-proof / registry-as-proof | `true` | `false` | **422** |
| Missing Australian disclaimer | `true` or review | `true` | **422** (conservative) |
| Uncertain classification | `false` | `true` | **422** |

**Never** return 200 with “approved for customers” semantics.

### 4.4 Mapping from `GuardResult`

| `GuardResult` field | HTTP / JSON field |
|---------------------|-------------------|
| `passed` | `export_guard_passed` |
| `blocked` | `export_guard_blocked` |
| `review_required` | `export_guard_review_required` |
| `violations` | `export_guard_violations` |
| `warnings` | `export_guard_warnings` |
| `customer_facing_allowed` | `customer_facing_allowed` |
| `externally_approved` | **Omit or always `false`** — never `true` |

---

## 5. Error handling plan

| Failure type | Detection | Enabled-mode behaviour |
|--------------|-----------|------------------------|
| Prohibited claim language | `detect_prohibited_claim_language`, `claim_blocked` | **422**, `export_guard_blocked=true` |
| Unsafe therapeutic | `unsafe_therapeutic_claim`, review flags | **422**, `export_guard_review_required=true`, not approved |
| v2 preview leakage | `detect_v2_preview_leakage` | **422**, violations include `v2_leakage` |
| Mock/demo as proof | `detect_mock_evidence_leakage` | **422** |
| Registry/metadata as proof | `detect_registry_as_proof_language` | **422** |
| Missing disclaimer | `_check_australian_disclaimers` | **422** or `review_required` (implement as **422** for customer-facing mode) |
| Uncertain / caution | `caution_wording`, ambiguous | **422** with `review_required` — no silent pass |
| Guard module error | Exception in validator | **500** — separate from guard block; log; do not mutate DB |

**Disabled mode:** none of the above run — existing 404/200 behaviour only.

---

## 6. Frontend / admin behaviour plan (planning only)

No frontend implementation in Phase 15.

| Surface | Future behaviour (Phase 15+ optional) |
|---------|----------------------------------------|
| Report page | On 422, show `export_guard_violations` summary + “Internal screening only — not approved for external use” |
| Dossier page | Same |
| Formulas page | Same for JSON guard failure |
| Ranked page | **No** guard UI; no v2 column |
| Evidence page | Unchanged; preview panel disclaimers unchanged |
| Export button (future) | Disable download when 422; show review queue message |

Copy guidelines:

- “Export blocked by claim guard (internal).”
- “Review required — not customer-facing approval.”
- “Not medical, legal, or regulatory advice.”
- Do not show `evidence_score_v2` as export approval.

---

## 7. Proposed implementation modules (future)

| Module | Responsibility |
|--------|----------------|
| `app/services/export_guard_enforcement.py` | `should_enforce()`, `enforce_markdown_export()`, `enforce_formula_export()`, `guard_result_to_422()` |
| `app/api/routes/phase2.py` | Call enforcement before `Response(...)` |
| `app/core/config.py` | `enable_export_claim_guards: bool = False` |

**Do not** duplicate guard logic in routes — single call to `validate_customer_facing_artifact()`.

---

## 8. Phase 15 implementation checklist

1. Add config flag + `.env.example` line.
2. Implement enforcement service (422 mapping only).
3. Wire three phase2 routes behind `if settings.enable_export_claim_guards`.
4. Implement `test_reg_v2_batch_e.py` (065–080).
5. Re-run Batches A–D + full suite.
6. Update README + `PHASE_15_IMPLEMENTATION.md`.
7. Sign-off doc after review.

---

## 9. Explicit non-goals (Phase 15)

- Claim-generation agent or endpoint
- Persisting guard outcomes
- Wiring v2 into reports as substantiation
- Changing ranking agent or `IngredientScore` writes
- Public/production enablement without human process review

---

*Normative for Phase 15 implementation. Does not change current runtime behaviour.*
