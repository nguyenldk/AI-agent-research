"""Canonical scoring weights — docs/scoring/ingredient_scoring_rubric.md only."""

from typing import TypedDict


class ScoringWeights(TypedDict):
    evidence: float
    fasting_relevance: float
    fasting_fit: float
    safety: float
    compliance: float
    formulation: float
    consumer_demand: float


SCORING_RUBRIC_VERSION = "canonical_v1"

CANONICAL_WEIGHTS: ScoringWeights = {
    "evidence": 0.25,
    "fasting_relevance": 0.20,
    "fasting_fit": 0.15,
    "safety": 0.15,
    "compliance": 0.10,
    "formulation": 0.10,
    "consumer_demand": 0.05,
}

DIMENSION_KEYS = tuple(CANONICAL_WEIGHTS.keys())


def validate_weights(weights: dict[str, float] | None = None) -> ScoringWeights:
    w = dict(CANONICAL_WEIGHTS)
    if weights:
        unknown = set(weights) - set(CANONICAL_WEIGHTS)
        if unknown:
            raise ValueError(f"Non-canonical weight keys not allowed: {unknown}")
        w.update(weights)
    total = sum(w.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"Weights must sum to 1.0, got {total}")
    return w  # type: ignore[return-value]
