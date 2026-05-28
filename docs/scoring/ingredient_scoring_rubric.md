# Ingredient Scoring Rubric

Total score out of 100.

## Weights

- Human evidence strength: 25%
- Fasting relevance: 20%
- Fasting-fit / does-not-break-fast suitability: 15%
- Safety: 15%
- Australian compliance and claim safety: 10%
- Formulation feasibility: 10%
- Consumer demand: 5%

## Evidence score (`canonical_v1` — rubric dimension)

**Important:** In production, the `evidence` dimension (25% weight) comes from the Scientific Evidence Agent’s **overall grade** mapped through `evidence_score_from_grade()` in `app/scoring/engine.py`. It is a **heuristic rubric score**, not a bibliometric or retrieval-derived evidence score.

- Phase 5–6 **retrieval** and **evidence quality** artifacts are **screening context only**; they do **not** change `canonical_v1` `total_score` or ranking order.
- **`evidence_score_v2`** (Phase 12 calculation module; Phase 13 gated shadow preview): **disabled by default**, available only through a **gated internal preview** API/UI path. It is **not** wired into `canonical_v1`, `total_score`, ranking, `/ranked` API, database persistence, formulas, dossiers, reports, exports, or claim generation.

Band guidance for human review (not automatic from PubMed):

- **90–100** = Multiple human RCTs or meta-analyses directly relevant to target benefit
- **70–89** = Human evidence exists but not perfectly matched to fasting drink use case
- **50–69** = Mechanistic or indirect human evidence
- **30–49** = Animal/in vitro or weak human evidence
- **0–29** = Unsupported or contradicted

## Fasting relevance

High score if ingredient helps hydration, perceived energy, appetite control, mental clarity, or fasting adherence.

## Fasting-fit

High score if low calorie, low sugar, minimal glycaemic concern, and accepted by fasting users.

## Safety

High score if safe at realistic drink dose with low side-effect risk.

## Compliance

High score if useful claims can be made as food-style or general wellness claims without disease or therapeutic implication.

## Formulation

High score if soluble, stable, pleasant-tasting, affordable, and practical in sachet/tub format.

## Consumer demand

High score if repeated real-world user claims and market interest exist.
