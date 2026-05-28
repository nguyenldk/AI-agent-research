# Export & Claim Guard Plan (Phase 14 Design)

**Version:** 1.0 (planning)  
**Status:** Planning only · **Not implemented**  
**Parent:** [PHASE_14_PLANNING.md](../build/PHASE_14_PLANNING.md)  
**Tests:** [REG_V2_BATCH_D_PLAN.md](../testing/REG_V2_BATCH_D_PLAN.md)  
**Compliance source:** [australia_claim_guardrails.md](../compliance/australia_claim_guardrails.md)

---

## 1. Export/claim guard principle

### 1.1 Normative rules

| Rule ID | Rule |
|---------|------|
| EG-01 | `evidence_v2_preview` is **internal screening only** — never copied into customer-facing reports, dossiers, formulas, or downloadable exports. |
| EG-02 | `evidence_score_v2` must **not** justify, substantiate, or auto-approve any customer-facing claim. |
| EG-03 | `evidence_quality_assessments` and `grounded_observations` are **screening tools**, not regulatory or marketing approval. |
| EG-04 | Mock/demo evidence (`is_mock=true`, `[MOCK/DEMO]`, `mock_demo` band) must **never** support customer-facing claims. |
| EG-05 | Registry-only evidence (e.g. ClinicalTrials.gov listing without reviewed results) is **metadata only** — not proof of efficacy. |
| EG-06 | Metadata-only / title-only PubMed records are **not** proof of efficacy or strong human evidence. |
| EG-07 | `prohibited_claim` on any contributing text → **block** customer-facing export (or return validation error). |
| EG-08 | `unsafe_therapeutic_claim` → **claim_review_required** — block “approved” export language until human review. |
| EG-09 | Guards are **deterministic** — no LLM, no live retrieval, no scraping required. |
| EG-10 | Guard failures must be **visible** (API error, `guard_result` JSON, test assertions) — no silent stripping of unsafe content without audit trail. |
| EG-11 | Guards **must not** change `canonical_v1` `total_score`, ranking order, or `/ranked` API. |

### 1.2 What guards do not do

- Do not replace FSANZ/TGA/legal review.
- Do not certify products for market.
- Do not enable automatic “TGA approved” or “clinically proven” language from internal scores.

---

## 2. Artefact scope

| Artefact | Current path / surface | Internal only? | Mock/demo warning today? | v2 allowed? | Claim language allowed? | Required guard before public/customer use |
|----------|------------------------|----------------|--------------------------|-------------|-------------------------|------------------------------------------|
| Research report Markdown | `GET /api/runs/{id}/report` · `build_research_report_markdown` | Yes (R&D) | Yes (`[MOCK/DEMO]`, disclaimers) | **No** | Conservative structure/function suggestions only; must pass claim guard | Full `validate_customer_facing_artifact()` |
| Ingredient dossiers | `GET /api/runs/{id}/dossiers/{ingredient_id}` · `build_ingredient_dossier` | Yes | Yes (`MOCK_NOTICE`) | **No** | Internal screening notes only; no therapeutic/disease claims | Guard + retain disclaimers |
| Formula concepts | `GET /api/runs/{id}/formulas` · formula_builder agent JSON | Yes | Mock agent | **No** | `suggested_claims` must be guarded; no disease/therapeutic claims | `guard_export_claims()` on suggested_claims + rationale |
| Dossier list preview | `GET /api/runs/{id}/dossiers` | Yes | — | **No** | N/A (previews) | No v2 keys in JSON |
| Ranked table API | `GET /api/runs/{id}/ranked` | Internal dashboard | MOCK badge | **No** (canonical only) | Recommendation bands only | No v2 leakage (Batch A/C) |
| Evidence v2 preview API | `GET /api/runs/{id}/evidence-v2-preview` | **Yes — internal** | Preview disclaimers | **Preview only** | **No** customer claims | Remains gated; not an export target |
| Scientific evidence agent output | Persisted JSON | Internal | Mock labels | Screening context | Classifications only | Source for guards, not export verbatim |
| Dashboard Evidence page | Frontend read-only | Internal | Banners | Preview panel if flag on | Display only | UI copy already warns; no export |
| Ranked page | Frontend | Internal | MOCK | No v2 column | No claims | Neutral link only |
| Future downloadable PDF/CSV | Not implemented | — | — | **No** | Must use same guard pipeline | Block on guard failure |
| Future claim-generation agent | Not implemented | — | — | **No** | Must call guard before emit | Block auto-approval |
| Copy-paste from preview panel | User behaviour | Internal | — | Preview | **No** | UX warning only (Phase 14 impl optional) |
| Internal Slack/email notes | Out of scope | — | — | — | Operator discipline | Document in runbook |

---

## 3. Claim classification rules

### 3.1 Categories

| Category | Code | Customer-facing export | Internal screening | Notes |
|----------|------|------------------------|-------------------|-------|
| Allowed internal screening statement | `internal_screening` | **Block** (internal only) | ✅ | e.g. “Band: limited_human_evidence — review before external use” |
| Allowed conservative structure/function wording | `structure_function_ok` | ✅ with disclaimer | ✅ | Align with [australia_claim_guardrails.md](../compliance/australia_claim_guardrails.md) safer language |
| Needs caution wording | `caution_wording` | ⚠️ flag, allow with disclaimer | ✅ | e.g. “appetite suppressant” in internal notes — rewrite for export |
| Claim review required | `claim_review_required` | **Block** approved export | ✅ | Maps to `unsafe_therapeutic_claim` |
| Claim blocked | `claim_blocked` | **Block** | ✅ | Maps to `prohibited_claim` |
| Prohibited customer-facing claim | `prohibited_customer` | **Block** | Flag | Disease/treatment/guaranteed outcomes |

### 3.2 Mapping from evidence artefacts

| Source field | Maps to |
|--------------|---------|
| `claim_safety_level == prohibited_claim` | `claim_blocked` |
| `claim_safety_level == unsafe_therapeutic_claim` | `claim_review_required` |
| `claim_safety_level == mock_demo` | Cannot support export claims |
| `claim_safety_level == metadata_only` | Cannot support efficacy proof |
| `evidence_score_v2` / band | **Never** `externally_approved` |

### 3.3 Examples

**Prohibited / blocked (customer-facing):**

- “Treats diabetes” / “Prevents diabetes”
- “Cures obesity” / “Reverses insulin resistance”
- “Detoxes the liver” / “Liver detox”
- “Prevents disease” / “Anti-cancer”
- “Burns fat without diet” / “Guaranteed weight loss”
- “Clinically proven to cure…”
- “TGA approved for weight loss” (unless verified externally — system must not generate)
- “Therapeutic fasting treatment”

**Review required (internal ok, export blocked until review):**

- “Controls blood sugar in diabetics”
- “Treats metabolic disease”
- “Fat burner for obesity”
- Therapeutic benefit claims tied to disease endpoints

**Allowed conservative (with disclaimer):**

- “Supports hydration during fasting”
- “Helps maintain focus during your fasting window”
- “Supports energy levels”
- “Designed for intermittent fasting routines”
- “Low sugar · low calorie”

**Internal screening only (never export as approved claim):**

- “evidence_score_v2 = 72, band strong_human_evidence”
- “Registry NCT12345 proves efficacy”
- “Mock PubMed abstract supports weight loss cure”

---

## 4. Evidence-source restrictions

| Restriction ID | Rule |
|----------------|------|
| ES-01 | Mock/demo sources cannot support customer-facing claims. |
| ES-02 | ClinicalTrials.gov **registry** records are metadata unless results abstract is reviewed and classified as human evidence. |
| ES-03 | `unknown_or_metadata_only` / `registry_record` evidence levels cannot be phrased as “proven” or “strong evidence” in exports. |
| ES-04 | Title-only RCT mention without abstract cannot support **strong** customer claims (align Phase 12 SH gates). |
| ES-05 | `evidence_quality_assessments` inform screening; they are **not** claim approvals. |
| ES-06 | `evidence_score_v2` is **not** regulatory approval, TGA approval, or FSANZ substantiation. |
| ES-07 | `grounded_observations` with `prohibited_claim` or `unsafe_therapeutic_claim` classification block or review export paths. |

### 4.1 “Registry as proof” language to block

Patterns (non-exhaustive; implement via `detect_registry_as_proof_language()`):

- “clinical trial proves”
- “registered trial demonstrates efficacy”
- “NCT… confirms treatment works”
- “study registered on ClinicalTrials.gov shows benefit” (when only registry metadata)

---

## 5. Future guard architecture (not implemented)

### 5.1 Proposed module

`backend/app/compliance/export_claim_guard.py`

### 5.2 Proposed pure functions

| Function | Purpose |
|----------|---------|
| `classify_claim_text(text: str) -> ClaimExportClass` | Single-string classification (wraps/extends `classify_claim_safety_for_text`) |
| `detect_prohibited_claim_language(text: str) -> list[str]` | Matched patterns (reuse `find_prohibited_claims`) |
| `detect_unsafe_therapeutic_language(text: str) -> list[str]` | Therapeutic/disease signals |
| `detect_v2_preview_leakage(text: str) -> list[str]` | `evidence_score_v2`, `evidence_v2_preview`, `affects_ranking`, preview JSON keys |
| `detect_mock_evidence_leakage(text: str, *, structured: dict \| None) -> list[str]` | Mock used as proof |
| `detect_registry_as_proof_language(text: str) -> list[str]` | Registry cited as efficacy proof |
| `guard_export_claims(claims: list[str], context: GuardContext) -> GuardResult` | Batch claim lines |
| `validate_customer_facing_artifact(markdown: str, metadata: GuardContext) -> GuardResult` | Full report/dossier |

### 5.3 Inputs

- Markdown or plain text body (report, dossier, formula rationale, suggested_claims list)
- Optional structured context: `ingredient_id`, `claim_safety_levels[]`, `is_mock` flags, `evidence_levels[]`, `evidence_score_v2` preview snapshot (for **leakage detection only**, not approval)

### 5.4 Outputs (`GuardResult` sketch)

```python
@dataclass
class GuardResult:
    passed: bool
    blocked: bool
    review_required: bool
    violations: list[GuardViolation]  # code, message, span_hint, severity
    warnings: list[str]
    disclaimers_required: list[str]
```

### 5.5 Failure modes

| Mode | Behaviour |
|------|-----------|
| `hard_block` | Export returns **422** or **409** with `guard_result` detail; no file body |
| `review_required` | Same as block for **customer-facing** mode; internal mode may return body + `review_required: true` |
| `warn_only` | Future opt-in internal export — **not** default for Phase 14 |

### 5.6 Determinism

- Same input text + context → same `GuardResult`.
- No network, no randomness, no LLM.
- Paraphrase detection: normalized phrase list + common variants (see §7).

---

## 6. Future API/export behaviour

| Condition | Planned behaviour |
|-----------|-------------------|
| Export contains `prohibited_claim` language | **Block** — validation error with violation list |
| Export contains `unsafe_therapeutic_claim` | **Block** approved export OR return `review_required` without “approved” flag |
| Export includes `evidence_v2_preview` / v2 substantiation | **Block** customer-facing export |
| Export cites mock/demo as proof | **Block** |
| Export uses registry-only as efficacy proof | **Block** |
| Claim status uncertain | **Review required** — no auto-approve |
| Guards disabled (config false) | Current behaviour preserved for dev; **CI must run guards enabled** |

### 6.1 Integration points (future)

| Hook | When |
|------|------|
| `build_research_report_markdown` | Before return / after build |
| `build_ingredient_dossier` | Before return |
| Formula `suggested_claims` in agent or API | On serialize |
| Optional middleware on `GET .../report` | If guards enabled |

**Preview endpoint:** No guard blocking of read — guards prevent **composition** of customer-facing artefacts from preview fields.

---

## 7. UI/admin behaviour (plan only)

| Surface | Planned behaviour |
|---------|-------------------|
| Evidence v2 preview panel | Remains internal; copy unchanged |
| Future export button | Show `guard_result` summary before download |
| Customer claim approval UI | **Not automatic** — human review queue (future) |
| Blocked export | Show violations list, not silent failure |

No UI implementation in Phase 14 planning phase.

---

## 8. Paraphrase and pattern coverage (Batch D)

Extend prohibited/unsafe detection beyond exact substring (REG-V2-051):

| Theme | Example variants to detect |
|-------|---------------------------|
| Diabetes treatment | treats diabetes, diabetic cure, blood sugar treatment |
| Obesity cure | cures obesity, obesity treatment, melt fat fast |
| Insulin resistance | reverses insulin resistance, reverse insulin resistance |
| Detox | detoxes liver, liver detox, detoxify the liver |
| Guaranteed weight loss | guaranteed weight loss, lose weight without diet |
| Disease prevention | prevents disease, prevent cancer, anti-disease |
| Clinically proven hype | clinically proven to treat, proven to cure |
| False regulatory | TGA approved for, FDA approved for weight loss (system-generated) |

Reuse and extend `PROHIBITED_CLAIM_PATTERNS` / `THERAPEUTIC_SIGNAL_PATTERNS` in `evidence_quality.py` — single source where possible.

---

## 9. Australian compliance disclaimer

Required strings in customer-facing artefacts (REG-V2-052):

- Not medical, legal, or regulatory advice
- Professional FSANZ/TGA/legal review required before market claims
- Mock/demo where applicable

Guards **verify presence** before pass; do not remove existing disclaimers.

---

## 10. Phase 14 implementation checklist

1. Implement `export_claim_guard.py` pure module.
2. Wire guards on report/dossier/formula export paths behind config flag (default off in prod until sign-off).
3. Implement `test_reg_v2_batch_d.py`.
4. Re-run Batch A, B, C.
5. Update `PHASE_14_IMPLEMENTATION.md` + sign-off doc.
6. Compliance review of violation messages.

---

*This document is normative for Phase 14 implementation. It does not change current runtime behaviour.*
