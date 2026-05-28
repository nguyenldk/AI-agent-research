# Evidence V2 Shadow API & UI — Implementation Plan (Phase 13)

**Version:** 1.0 (planning)  
**Status:** Planning only · **Not implemented**  
**Module:** Phase 12 `app/scoring/evidence_v2.py` (unchanged behaviour until Phase 13 code)  
**Tests:** [REG_V2_BATCH_C_PLAN.md](../testing/REG_V2_BATCH_C_PLAN.md)  
**Phase summary:** [PHASE_13_PLANNING.md](../build/PHASE_13_PLANNING.md)

---

## 1. Shadow-only principle

| Rule | Requirement |
|------|-------------|
| S-01 | `evidence_v2_preview` is **internal read-only** screening — not FSANZ/TGA substantiation |
| S-02 | Must **not** replace or override `canonical_v1` dimension scores |
| S-03 | Must **not** change `total_score` or `composite_score` |
| S-04 | Must **not** change rank order or `IngredientScore.rank` |
| S-05 | Must **not** be consumed by formula builder, dossiers, reports, exports, or claim generation |
| S-06 | Every API response and UI surface must include **preview / shadow / non-ranking** labelling |
| S-07 | Mock/demo evidence must **not** display as comparable numeric strength (null + band per Phase 12) |
| S-08 | Default deployment: preview **invisible** (flag off) — identical to Phase 12 |

**Normative calculation:** Always delegate to `compute_evidence_score_v2()` — no duplicate scoring logic in routes or UI.

---

## 2. Feature flag / config gate

### Recommended setting

| Variable | Default | Scope |
|----------|---------|--------|
| `ENABLE_EVIDENCE_V2_PREVIEW` | **`false`** | Backend + frontend (see below) |

Optional alias (implementation may use one only):

| Variable | Default | Notes |
|----------|---------|-------|
| `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW` | **`false`** | Frontend gate — must mirror backend; UI hidden when false |

**Do not** introduce `EVIDENCE_SCORING_MODE=shadow` in Phase 13 unless documented as alias of the same gate. Avoid multiple conflicting flags.

### Required behaviour

| Flag | Backend | Frontend | Ranked API |
|------|---------|----------|------------|
| `false` (default) | No preview route registration **or** route returns **404** | No v2 panel, no links | **Identical** to Phase 12 |
| `true` (opt-in) | Preview endpoint active | Evidence page panel + optional link | **Still no v2 fields** on `/ranked` |

### CI / production

- CI runs with `ENABLE_EVIDENCE_V2_PREVIEW=false`.
- Separate optional CI job may set `true` and run REG-V2 Batch C only.
- Production default remains `false` until explicit product sign-off.

### Validation at startup (future)

Log one line when preview enabled:  
`Evidence v2 preview ENABLED — internal screening only; canonical_v1 ranking unchanged.`

---

## 3. API shape plan

### Option A — Dedicated preview endpoint (RECOMMENDED)

```
GET /api/runs/{run_id}/evidence-v2-preview
GET /api/runs/{run_id}/evidence-v2-preview/{ingredient_id}   # optional per-ingredient
```

**When flag false:** `404 Not Found` or `403` with clear message (prefer **404** to avoid discovery).

**When flag true:** JSON preview document (run-level or per-ingredient).

#### Run-level response (proposed)

```json
{
  "run_id": "uuid",
  "preview_enabled": true,
  "evidence_scoring_version": "evidence_v2_preview",
  "scoring_rubric_version": "canonical_v1",
  "scoring_disclaimer": "Preview only — does not affect total_score or ranking. Not medical, legal, or regulatory advice.",
  "ingredients": [
    {
      "ingredient_id": "caffeine",
      "ingredient_name": "Caffeine",
      "evidence_score_v2": 42.4,
      "band": "weak_indirect_evidence",
      "display": null,
      "claim_blocked": false,
      "claim_review_required": false,
      "claim_block_reason": null,
      "strong_human_gates_passed": true,
      "strong_human_gate_failures": [],
      "mock_source_ids": [],
      "real_source_ids": ["pubmed:caffeine:001"],
      "uncertainty_flags": [],
      "rationale": ["evidence_v2 preview for caffeine; not used for canonical_v1 ranking."]
    }
  ],
  "unavailable_reason": null
}
```

#### Unavailable run (missing agent output)

```json
{
  "run_id": "uuid",
  "preview_enabled": true,
  "ingredients": [],
  "unavailable_reason": "scientific_evidence_output_missing"
}
```

HTTP **200** with empty ingredients + reason — not fabricated scores.

#### Mock-only ingredient (embedded in ingredients[])

```json
{
  "ingredient_id": "caffeine",
  "evidence_score_v2": null,
  "band": "mock_demo_not_scored",
  "display": "Mock/demo only — not scored",
  "claim_blocked": false,
  "claim_review_required": false
}
```

### Option B — Nested field on `/ranked` (NOT recommended for Phase 13)

```json
"ranked_ingredients": [{
  "ingredient_id": "...",
  "total_score": 81.3,
  "evidence_v2_preview": { ... }
}]
```

| Factor | Option A | Option B |
|--------|----------|----------|
| Backward compatibility | **Highest** — ranked unchanged | Risk to golden clients |
| REG-V2 Batch A | No change to golden files | May require golden refresh or strict omit-when-disabled |
| Mental model | Clear separation | Blurs rank vs preview |
| Dashboard ranked table | Link only | Temptation to show badge |

**Recommendation:** **Option A only** for Phase 13. Revisit Option B in a later phase only with explicit API version bump and golden sign-off.

### Ranked API — Phase 13 invariant

`GET /api/runs/{run_id}/ranked` response shape **must remain byte-compatible** with Phase 11 golden when `ENABLE_EVIDENCE_V2_PREVIEW=false`.

When flag `true`, **still omit** `evidence_v2_preview` from `/ranked` (link to dedicated endpoint instead).

### Data loading (endpoint handler, future)

1. Load `scientific_evidence` agent output from DB (`Orchestrator.get_agent_output`).
2. Extract per ingredient: `evidence_quality_assessments`, `grounded_observations`, `evidence_sources`.
3. For each ingredient in run (or requested id): `compute_evidence_score_v2(...)`.
4. Return aggregated JSON — **no writes** to `IngredientScore` or any table.

**Forbidden in handler:** live retrieval, LLM, scraping, pilot import, recomputing Phase 6 quality heuristics differently from persisted assessments.

---

## 4. UI shape plan

### Recommended placement

| Surface | Phase 13 | Rationale |
|---------|----------|-----------|
| **Evidence page** (`/runs/[runId]/evidence`) | **Primary** — new collapsible “Evidence v2 preview (internal)” panel | Aligns with Phase 5–7 artifacts; avoids rank confusion |
| **Ranked page** | **No numeric v2 column** | Prevents users comparing preview to `total_score` |
| **Ranked page** | Optional text link: “V2 preview” → evidence page anchor | Neutral navigation only |
| **Formulas / dossiers / report** | **No v2** | Phase 14+ scope |
| **Home / overview** | **No v2** | Noise |

### UI gating

- Render panel only when `NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=true` **and** API returns 200.
- If flag false: panel **not mounted** (no empty placeholder implying missing feature).

### Required copy (English AU)

| ID | String |
|----|--------|
| UI-01 | **Evidence v2 preview (internal)** |
| UI-02 | Preview only — does not affect ranking |
| UI-03 | Not a customer-facing claim |
| UI-04 | Not medical, legal, or regulatory advice |
| UI-05 | Mock/demo evidence is not scored as real evidence |
| UI-06 | Registry or metadata-only evidence is not proof of efficacy |
| UI-07 | Claim-blocked ingredients require review before any external use |
| UI-08 | [MOCK/DEMO OUTPUT] — retain existing site banner |

**Per-state headlines** (from Phase 10 §7): reuse `mock_demo_not_scored`, `claim_blocked`, `claim_review_required`, `metadata_only_evidence`, `registry_only_evidence`, `evidence_score_v2_unavailable`.

### Accessibility

- `claim_blocked`: `role="alert"`.
- Informational bands: `role="status"`.
- Do not use success/green styling for preview scores.

### API client (frontend, future)

```typescript
// Only when NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW=true
GET ${API}/api/runs/${runId}/evidence-v2-preview
```

No change to existing ranked/evidence fetches when flag false.

---

## 5. Data source plan

### Allowed inputs (read-only, persisted)

| Artifact | Source | Use |
|----------|--------|-----|
| `evidence_quality_assessments` | `scientific_evidence` agent JSON | Primary v2 input |
| `grounded_observations` | Same agent output | Relevance / prohibited scan |
| `evidence_sources` | Same agent output | `is_mock` defence in depth |
| Ingredient list | Run ingredients or evidence profiles | Iteration keys |

### Forbidden inputs / actions

| Forbidden | Reason |
|-----------|--------|
| Live PubMed / CT.gov calls on preview | REG-V2 + MASTER_BUILD_PROMPT |
| Scraping | Out of scope |
| Real LLM | `AGENT_MODE=mock` only |
| Pilot CSV / upload loop | Not enabled |
| User-uploaded ad hoc evidence | No new data path |
| Claim-generation pipeline | Phase 14 |
| Re-running quality classifier with different version | Audit drift — use persisted assessments only |

### Phase 1 runs

Preview endpoint may return `unavailable_reason: phase1_run_no_aggregated_preview` or support per-ingredient preview from agent output if scientific_evidence exists. **Do not** require Phase 2 `/ranked` for preview.

---

## 6. Storage decision

| Approach | Phase 13 |
|----------|----------|
| **On-demand compute** | **Yes — default** |
| Persist to `IngredientScore` | **No** |
| New DB table / migration | **No** |
| Cache in Redis / file | **No** (optional in-memory per request only) |

Recompute on each preview GET from frozen agent output. Tag response with `evidence_scoring_version: evidence_v2_preview`.

Future persistence (Phase 13b+) requires separate sign-off and must not overwrite canonical columns.

---

## 7. Error / missing data behaviour

| Condition | Preview behaviour |
|-----------|-------------------|
| Flag disabled | 404 on preview route; UI hidden |
| Run not found | 404 |
| `scientific_evidence` agent missing | `unavailable_reason`; empty `ingredients`; **no zeros** |
| Assessments empty for ingredient | `evidence_score_v2: null`, band or `unavailable` per ingredient with rationale |
| Mock-only assessments | `evidence_score_v2: null`, `band: mock_demo_not_scored`, `display` per Phase 12 |
| `prohibited_claim` | `evidence_score_v2: 0`, `claim_blocked: true` |
| `unsafe_therapeutic_claim` | cap ≤ 25, `claim_review_required: true` |
| Observation prohibited text | Same as assessment prohibited (Phase 12) |
| Phase 2-only run without evidence agent | Unavailable — do not invent |

**Never:** infer efficacy from registry metadata alone; fabricate RCT labels; show mock audit score as primary numeric.

---

## 8. Phase 13 implementation boundary

### Allowed (future implementation)

- Register gated preview route(s) under `ENABLE_EVIDENCE_V2_PREVIEW`
- Handler calls `compute_evidence_score_v2()` only
- Evidence page panel + tests
- Optional ranked → evidence link (text only)
- `REG_V2_BATCH_C` tests in `test_reg_v2_batch_c.py`
- `.env.example` documentation
- Phase 13 sign-off doc

### Not allowed (Phase 13)

- Change `canonical_v1` weights or `compute_total_score`
- Change ranking agent or sort key
- Add `evidence_v2_preview` to `/ranked` (defer Option B)
- Persist v2 to database
- Wire v2 into formulas, dossiers, reports, exports, claims
- Enable preview by default
- `EVIDENCE_SCORING_MODE=experimental` or `canonical_v2`
- LLM, scraping, pilot loop, pgvector
- Phase 14 export guards (may prepare copy only)
- Live retrieval on preview request

---

## 9. Sign-off criteria (implementation phase)

Before Phase 13 implementation sign-off:

| # | Criterion |
|---|-----------|
| 1 | REG-V2 Batch A (001–010) pass unchanged |
| 2 | REG-V2 Batch B (011–022) pass |
| 3 | REG-V2 Batch C (023–032+) pass |
| 4 | `ENABLE_EVIDENCE_V2_PREVIEW=false` default in env example + CI |
| 5 | Ranked API golden match when flag false |
| 6 | Preview endpoint 404 when flag false |
| 7 | No DB migration |
| 8 | UI copy reviewed (compliance) |
| 9 | MASTER_BUILD_PROMPT warning still accurate |
| 10 | No export/report/dossier/formula references to v2 |

---

## 10. Open items (notes, not blockers)

| Note | Handling |
|------|----------|
| Phase 10 §6.2 suggested nested ranked field | **Superseded** by Phase 13 Option A for implementation |
| Per-ingredient vs run-level endpoint | Implement run-level first; add `/{ingredient_id}` if needed |
| Phase 1 preview support | Document as best-effort from agent JSON |

---

*Planning only. Production behaviour remains Phase 12.*
