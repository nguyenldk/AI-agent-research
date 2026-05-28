"""Ingredient scoring engine — canonical rubric only."""

from typing import Any

from app.scoring.weights import CANONICAL_WEIGHTS, DIMENSION_KEYS, ScoringWeights, validate_weights


def clamp_score(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def compute_total_score(
    dimension_scores: dict[str, float],
    weights: ScoringWeights | None = None,
) -> float:
    """
    total = sum(weight_i * score_i) for each canonical dimension.
    Missing dimensions are treated as 0.
    """
    w = validate_weights(dict(weights) if weights else None)
    total = 0.0
    for key in DIMENSION_KEYS:
        score = clamp_score(float(dimension_scores.get(key, 0.0)))
        total += w[key] * score
    return round(total, 2)


def recommendation_from_total(total: float) -> str:
    if total >= 80:
        return "strong_include"
    if total >= 65:
        return "include_conditional"
    if total >= 50:
        return "hold"
    return "exclude"


def evidence_score_from_grade(grade: str) -> float:
    """Map evidence agent grade to 0–100 evidence dimension (rubric bands)."""
    mapping = {
        "A": 95.0,
        "B": 78.0,
        "C": 58.0,
        "D": 38.0,
        "Insufficient": 15.0,
        "Strong": 95.0,
        "Moderate": 78.0,
        "Emerging": 58.0,
        "Weak": 38.0,
        "Unsupported": 15.0,
        "Contradicted": 10.0,
    }
    return mapping.get(grade, 50.0)


def safety_score_from_status(status: str) -> float:
    return {"acceptable": 90.0, "caution": 55.0, "reject": 10.0}.get(status, 50.0)


def compliance_score_from_permitted(permitted: bool, tga_risk: str | None = None) -> float:
    if not permitted:
        return 15.0
    risk = (tga_risk or "low").lower()
    if risk == "high":
        return 40.0
    if risk == "medium":
        return 65.0
    return 85.0


def formulation_score_from_status(status: str) -> float:
    return {"feasible": 88.0, "challenging": 55.0, "infeasible": 12.0}.get(status, 50.0)


def build_dimension_scores(
    *,
    evidence_grade: str = "C",
    fasting_relevance: float = 70.0,
    fasting_fit: float = 70.0,
    safety_status: str = "acceptable",
    compliance_permitted: bool = True,
    tga_risk: str = "low",
    feasibility_status: str = "feasible",
    consumer_demand: float = 60.0,
) -> dict[str, float]:
    return {
        "evidence": evidence_score_from_grade(evidence_grade),
        "fasting_relevance": clamp_score(fasting_relevance),
        "fasting_fit": clamp_score(fasting_fit),
        "safety": safety_score_from_status(safety_status),
        "compliance": compliance_score_from_permitted(compliance_permitted, tga_risk),
        "formulation": formulation_score_from_status(feasibility_status),
        "consumer_demand": clamp_score(consumer_demand),
    }


def score_ingredient(
    dimension_scores: dict[str, float],
    confidence: float | None = None,
) -> dict[str, Any]:
    total = compute_total_score(dimension_scores)
    return {
        "dimension_scores": {k: round(dimension_scores.get(k, 0.0), 2) for k in DIMENSION_KEYS},
        "total_score": total,
        "recommendation": recommendation_from_total(total),
        "confidence_score": round(confidence if confidence is not None else 0.75, 3),
        "weights_used": dict(CANONICAL_WEIGHTS),
    }
