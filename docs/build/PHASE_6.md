# Phase 6 — Evidence Quality Evaluation Foundation

## Purpose

Phase 6 adds **deterministic evidence quality assessment** for each retrieved source: evidence level, study type, confidence, uncertainty flags, and claim safety classification. This prepares for future evidence-informed scoring but **does not change** `canonical_v1` weights, `total_score`, or ranking order.

## What it does

For each `EvidenceSource` attached by the Scientific Evidence Agent, the system generates one `EvidenceQualityAssessment` linked by `source_id`:

- Classifies evidence strength from metadata (title, abstract, source type)
- Flags registry and metadata-only records conservatively
- Assigns observation-level confidence (0–1, capped at 0.60 for live metadata)
- Detects prohibited or therapeutic claim wording
- Lists `uncertainty_flags` for downstream review

Output field: `EvidenceOutput.evidence_quality_assessments` (additive).

## Evidence level definitions

| Value | Meaning |
|-------|---------|
| `systematic_review_or_meta_analysis` | Title/metadata suggests SR or meta-analysis |
| `randomized_controlled_trial` | Title suggests RCT |
| `human_clinical_study` | Title suggests clinical trial |
| `observational_human_study` | Observational / cohort signals |
| `mechanistic_human_evidence` | Mechanistic human wording |
| `animal_or_in_vitro` | Animal or in vitro signals |
| `registry_record` | ClinicalTrials.gov listing — **not efficacy proof** |
| `review_or_background` | Narrative review / guideline type |
| `unknown_or_metadata_only` | PubMed record without usable abstract |
| `mock_demo` | Mock retrieval source |

## Claim safety levels

| Value | Meaning |
|-------|---------|
| `safe_structure_function` | Low-risk structure/function style wording |
| `cautious_support` | Conservative support language only |
| `insufficient_evidence` | Cannot support a product claim |
| `unsafe_therapeutic_claim` | Therapeutic framing detected |
| `prohibited_claim` | Banned patterns (cure, treats disease, guaranteed weight loss, etc.) |
| `metadata_only` | Registry/metadata — not proof of efficacy |
| `mock_demo` | Mock source |

## Uncertainty flags

Examples: `metadata_only`, `no_abstract`, `no_human_data_detected`, `disease_context_only`, `non_fasting_context`, `safety_signal_possible`, `dose_not_established`, `formulation_context_missing`, `mock_source`, `trial_not_completed`, `conflicting_evidence_possible`.

## Confidence scoring rules

- Deterministic heuristics only — **no LLM**
- `RETRIEVAL_MODE=disabled` → no assessments (no fake confidence)
- Mock sources → `confidence_score` ≈ 0.35, `evidence_level=mock_demo`
- Registry records → capped low (~0.28); not treated as efficacy proof
- Human study titles (RCT, clinical trial) → higher than registry, still capped at **0.60**
- `metadata_only` / `no_abstract` flags reduce confidence further

## Module

| Path | Role |
|------|------|
| `backend/app/agents/evidence_quality.py` | Classification and assessment functions |
| `backend/app/schemas/agents/evidence.py` | `EvidenceQualityAssessment` schema |
| `backend/app/agents/evidence_agent.py` | Populates `evidence_quality_assessments` |

## Limitations

- Heuristic title/abstract parsing only — not full-text methods review
- Not clinical, legal, or FSANZ/TGA substantiation
- **Not wired to ranking or `total_score`**
- Live retrieval remains opt-in (`RETRIEVAL_MODE=live_optional`)

## Future path

A later phase may map `evidence_quality_assessments` into the evidence dimension of scoring. Phase 6 intentionally stops before that integration.

## Forbidden (unchanged)

- Real LLM generation
- Consumer / social scraping
- Pilot loop
- TGA/FSANZ live retrieval
- Disease-treatment or guaranteed weight-loss claims in generated output

## Verification

```powershell
cd backend
alembic upgrade head
pytest -v
```
