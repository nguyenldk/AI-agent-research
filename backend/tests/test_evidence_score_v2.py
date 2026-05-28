"""Unit tests for pure evidence_score_v2 module (Phase 12)."""

from __future__ import annotations

import copy

import pytest

from app.scoring.evidence_v2 import (
    BAND_METADATA,
    BAND_MOCK_NOT_SCORED,
    BAND_MODERATE,
    BAND_PROHIBITED,
    BAND_STRONG,
    compute_evidence_score_v2,
    is_evidence_v2_module_enabled,
)


def _assessment(**overrides):
    base = {
        "assessment_id": "qa-1",
        "ingredient_id": "caffeine",
        "ingredient_name": "Caffeine",
        "source_id": "pubmed:caffeine:001",
        "source_type": "pubmed",
        "evidence_level": "randomized_controlled_trial",
        "study_type": "randomized_controlled_trial",
        "human_relevance": "moderate",
        "fasting_relevance": "moderate",
        "safety_relevance": "not_assessed",
        "directness": "direct human outcome",
        "confidence_score": 0.55,
        "limitations": [],
        "claim_safety_level": "cautious_support",
        "uncertainty_flags": [],
        "is_mock": False,
    }
    base.update(overrides)
    return base


def _source(**overrides):
    base = {
        "source_id": "pubmed:caffeine:001",
        "source_type": "pubmed",
        "title": "RCT fasting hydration",
        "ingredient_query": "caffeine",
        "citation_text": "Mock citation",
        "is_mock": False,
        "pmid": "PMID001",
    }
    base.update(overrides)
    return base


def test_module_disabled_by_default():
    assert is_evidence_v2_module_enabled() is False


def test_mock_only_returns_null():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(
                source_id="mock:1",
                evidence_level="mock_demo",
                claim_safety_level="mock_demo",
                is_mock=True,
            )
        ],
        evidence_sources=[{"source_id": "mock:1", "is_mock": True}],
    )
    assert result.evidence_score_v2 is None
    assert result.band == BAND_MOCK_NOT_SCORED
    assert result.display == "Mock/demo only — not scored"


def test_mock_excluded_from_real_pool():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="real:1"),
            _assessment(
                source_id="mock:1",
                evidence_level="mock_demo",
                claim_safety_level="mock_demo",
                is_mock=True,
            ),
        ],
        evidence_sources=[
            _source(source_id="real:1"),
            {"source_id": "mock:1", "is_mock": True, "source_type": "other", "title": "m"},
        ],
    )
    assert "mock:1" in result.mock_source_ids
    assert "mock:1" not in result.real_source_ids
    assert "real:1" in result.real_source_ids
    assert result.evidence_score_v2 is not None


def test_prohibited_claim_zero_and_blocked():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(claim_safety_level="prohibited_claim"),
        ],
    )
    assert result.evidence_score_v2 == 0.0
    assert result.claim_blocked is True
    assert result.band == BAND_PROHIBITED


def test_unsafe_therapeutic_caps_at_25():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", claim_safety_level="unsafe_therapeutic_claim"),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                evidence_level="human_clinical_study",
            ),
        ],
        evidence_sources=[
            _source(source_id="pubmed:1"),
            _source(source_id="pubmed:2", pmid="PMID002"),
        ],
    )
    assert result.claim_review_required is True
    assert result.evidence_score_v2 is not None
    assert result.evidence_score_v2 <= 25.0


def test_registry_metadata_cannot_reach_strong_band():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(
                source_id="reg:1",
                source_type="clinical_trials",
                evidence_level="registry_record",
                claim_safety_level="metadata_only",
                human_relevance="registry_only",
                fasting_relevance="low",
                directness="registry_metadata_only",
                uncertainty_flags=["metadata_only", "no_human_data_detected"],
            ),
            _assessment(
                source_id="reg:2",
                assessment_id="qa-2",
                source_type="clinical_trials",
                evidence_level="registry_record",
                claim_safety_level="metadata_only",
                human_relevance="registry_only",
                uncertainty_flags=["metadata_only"],
            ),
        ],
    )
    assert result.band != BAND_STRONG
    assert result.evidence_score_v2 is not None
    assert result.evidence_score_v2 <= 34.0


def test_title_only_rct_cannot_reach_strong_band():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(
                source_id="pubmed:1",
                uncertainty_flags=["no_abstract"],
                confidence_score=0.35,
            ),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                uncertainty_flags=["no_abstract"],
                confidence_score=0.40,
            ),
        ],
        evidence_sources=[_source(source_id="pubmed:1"), _source(source_id="pubmed:2", pmid="P2")],
    )
    assert result.strong_human_gates_passed is False
    assert result.band != BAND_STRONG


def test_strong_band_requires_sh_gates():
    passing = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", confidence_score=0.60),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                evidence_level="systematic_review_or_meta_analysis",
                confidence_score=0.65,
            ),
        ],
        evidence_sources=[_source(source_id="pubmed:1"), _source(source_id="pubmed:2", pmid="P2")],
        grounded_observations=[
            {
                "observation_id": "obs-1",
                "ingredient_id": "caffeine",
                "observation_type": "fasting_relevance",
                "statement": "Supports hydration during fasting routine.",
                "source_ids": ["pubmed:1"],
                "confidence": 0.6,
                "is_mock": False,
            }
        ],
    )
    assert passing.strong_human_gates_passed is True
    assert passing.strong_human_gate_failures == []
    # SH gates are necessary but not sufficient for strong band label (conservative formula).
    if passing.evidence_score_v2 is not None and passing.evidence_score_v2 >= 75.0:
        assert passing.band == BAND_STRONG


def test_conflicting_evidence_prevents_strong_band():
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", uncertainty_flags=["conflicting_evidence_possible"]),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                uncertainty_flags=["conflicting_evidence_possible"],
            ),
        ],
        evidence_sources=[_source(source_id="pubmed:1"), _source(source_id="pubmed:2", pmid="P2")],
    )
    assert result.strong_human_gates_passed is False
    assert result.band != BAND_STRONG


def test_formulation_context_missing_reduces_score():
    with_flag = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[_assessment(uncertainty_flags=["formulation_context_missing"])],
    )
    without = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[_assessment(uncertainty_flags=[])],
    )
    assert with_flag.evidence_score_v2 is not None
    assert without.evidence_score_v2 is not None
    assert with_flag.evidence_score_v2 <= without.evidence_score_v2


def test_does_not_mutate_inputs():
    assessments = [_assessment()]
    observations = [
        {
            "observation_id": "o1",
            "ingredient_id": "caffeine",
            "observation_type": "fasting_relevance",
            "statement": "Screening only.",
            "source_ids": ["pubmed:caffeine:001"],
            "confidence": 0.5,
            "is_mock": False,
        }
    ]
    sources = [_source()]
    before_a = copy.deepcopy(assessments)
    before_o = copy.deepcopy(observations)
    before_s = copy.deepcopy(sources)
    compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=assessments,
        grounded_observations=observations,
        evidence_sources=sources,
    )
    assert assessments == before_a
    assert observations == before_o
    assert sources == before_s
