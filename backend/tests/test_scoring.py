import pytest

from app.scoring.engine import (
    compute_total_score,
    evidence_score_from_grade,
    recommendation_from_total,
    score_ingredient,
)
from app.scoring.weights import CANONICAL_WEIGHTS, validate_weights


def test_canonical_weights_sum_to_one():
    w = validate_weights()
    assert abs(sum(w.values()) - 1.0) < 1e-6


def test_reject_non_canonical_weight_keys():
    with pytest.raises(ValueError, match="Non-canonical"):
        validate_weights({"safety": 0.5, "evidence": 0.5, "extra": 0.1})


def test_compute_total_score_formula():
    dims = {k: 100.0 for k in CANONICAL_WEIGHTS}
    assert compute_total_score(dims) == 100.0


def test_compute_total_score_weighted():
    dims = {
        "evidence": 100.0,
        "fasting_relevance": 0.0,
        "fasting_fit": 0.0,
        "safety": 0.0,
        "compliance": 0.0,
        "formulation": 0.0,
        "consumer_demand": 0.0,
    }
    assert compute_total_score(dims) == 25.0


def test_evidence_grade_mapping():
    assert evidence_score_from_grade("A") >= 90
    assert evidence_score_from_grade("Insufficient") < 30


def test_recommendation_bands():
    assert recommendation_from_total(85) == "strong_include"
    assert recommendation_from_total(70) == "include_conditional"
    assert recommendation_from_total(55) == "hold"
    assert recommendation_from_total(40) == "exclude"


def test_score_ingredient_returns_canonical_weights():
    result = score_ingredient({"evidence": 80, "fasting_relevance": 70, "fasting_fit": 75, "safety": 90, "compliance": 85, "formulation": 88, "consumer_demand": 60})
    assert result["weights_used"] == dict(CANONICAL_WEIGHTS)
    assert 0 <= result["total_score"] <= 100
