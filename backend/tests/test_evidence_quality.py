"""Phase 6 — evidence quality evaluation tests (deterministic, no network)."""

from __future__ import annotations

import urllib.request
from unittest.mock import MagicMock

import pytest

from app.agents.discovery_agent import IngredientDiscoveryAgent
from app.agents.evidence_agent import ScientificEvidenceAgent
from app.agents.evidence_grounding import validate_agent_grounding
from app.agents.evidence_quality import (
    assess_source_quality,
    assess_sources_for_ingredient,
    classify_claim_safety_for_text,
    classify_evidence_level,
    compute_confidence_score,
    detect_uncertainty_flags,
    find_prohibited_claims,
)
from app.core.config import Settings
from app.retrieval.mock_sources import MockEvidenceRetriever
from app.retrieval.normalize import normalize_clinical_trial_study, normalize_pubmed_article
from app.schemas.agents.evidence import EvidenceOutput
from app.services.evidence_retrieval_service import EvidenceRetrievalService


def _pubmed_source(*, title: str, abstract: str | None, pmid: str = "1") -> object:
    return normalize_pubmed_article(
        ingredient_query="caffeine",
        pmid=pmid,
        title=title,
        abstract=abstract,
        authors=[],
        journal="Test Journal",
        year=2021,
        doi=None,
        raw={},
    )


def _trial_source(*, title: str = "Trial", summary: str | None = "Registry summary") -> object:
    return normalize_clinical_trial_study(
        ingredient_query="caffeine",
        nct_id="NCT00000001",
        title=title,
        summary=summary,
        status="Recruiting",
        raw={},
    )


def test_mock_sources_classify_as_mock_demo():
    sources = MockEvidenceRetriever().retrieve("caffeine", limit=1)
    level = classify_evidence_level(sources[0])
    assessment = assess_source_quality(
        sources[0],
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="mock",
    )
    assert level == "mock_demo"
    assert assessment["evidence_level"] == "mock_demo"
    assert assessment["claim_safety_level"] == "mock_demo"
    assert assessment["is_mock"] is True
    assert "mock_source" in assessment["uncertainty_flags"]


def test_clinical_trials_registry_not_proof_of_efficacy():
    source = _trial_source()
    assessment = assess_source_quality(
        source,
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="live_optional",
    )
    assert assessment["evidence_level"] == "registry_record"
    assert assessment["claim_safety_level"] == "metadata_only"
    assert "metadata_only" in assessment["uncertainty_flags"]
    assert any("not proof" in lim.lower() for lim in assessment["limitations"])


def test_pubmed_without_abstract_flagged_metadata_only():
    source = _pubmed_source(title="Hydration study", abstract=None)
    level = classify_evidence_level(source)
    flags = detect_uncertainty_flags(source, level, retrieval_mode="live_optional")
    assessment = assess_source_quality(
        source,
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="live_optional",
    )
    assert level == "unknown_or_metadata_only"
    assert "no_abstract" in flags
    assert "metadata_only" in flags
    assert assessment["claim_safety_level"] == "metadata_only"


def test_source_quality_classification_is_deterministic():
    source = _pubmed_source(
        title="Randomized controlled trial of hydration during fasting",
        abstract="A randomized controlled trial in adults examining hydration during intermittent fasting.",
    )
    a1 = assess_source_quality(
        source,
        ingredient_id="x",
        ingredient_name="X",
        retrieval_mode="live_optional",
    )
    a2 = assess_source_quality(
        source,
        ingredient_id="x",
        ingredient_name="X",
        retrieval_mode="live_optional",
    )
    assert a1 == a2
    assert a1["evidence_level"] == "randomized_controlled_trial"


def test_human_clinical_higher_confidence_than_registry():
    pubmed = _pubmed_source(
        title="Randomized controlled trial of electrolytes during fasting",
        abstract="Human clinical trial with fasting-compatible hydration outcomes reported.",
    )
    trial = _trial_source()
    pubmed_assessment = assess_source_quality(
        pubmed,
        ingredient_id="c",
        ingredient_name="C",
        retrieval_mode="live_optional",
    )
    trial_assessment = assess_source_quality(
        trial,
        ingredient_id="c",
        ingredient_name="C",
        retrieval_mode="live_optional",
    )
    assert pubmed_assessment["confidence_score"] > trial_assessment["confidence_score"]


def test_prohibited_claim_wording_detected():
    assert find_prohibited_claims("This ingredient cures diabetes.")
    assert find_prohibited_claims("Reverses insulin resistance in all patients.")
    assert find_prohibited_claims("Guaranteed weight loss without diet.")
    assert find_prohibited_claims("Detoxes liver toxins.")
    source = _pubmed_source(
        title="Herb cures diabetes fast",
        abstract="Clinically proven cure for type 2 diabetes.",
    )
    assessment = assess_source_quality(
        source,
        ingredient_id="x",
        ingredient_name="X",
        retrieval_mode="live_optional",
    )
    assert assessment["claim_safety_level"] == "prohibited_claim"


def test_safe_structure_function_wording_passes():
    assert classify_claim_safety_for_text("Supports hydration during fasting.") == "safe_structure_function"
    assert classify_claim_safety_for_text(
        "Screening evidence suggests possible fasting-context relevance; insufficient for efficacy claims."
    ) in ("cautious_support", "insufficient_evidence", "metadata_only")
    assert not find_prohibited_claims("May support fasting adherence in healthy adults.")


def test_disabled_retrieval_no_fake_quality_assessments():
    assessments = assess_sources_for_ingredient(
        [],
        ingredient_id="sodium_chloride",
        ingredient_name="Sodium chloride",
        retrieval_mode="disabled",
    )
    assert assessments == []


@pytest.fixture
def evidence_context(sample_context):
    discovery = IngredientDiscoveryAgent().run(sample_context)
    sample_context.discovery = discovery
    sample_context.config = {
        **sample_context.config,
        "retrieval_mode": "mock",
        "retrieval_timeout_seconds": 5.0,
    }
    return sample_context


def test_scientific_evidence_agent_includes_quality_assessments(evidence_context):
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert len(validated.evidence_quality_assessments) >= 1
    assert all(a.source_id for a in validated.evidence_quality_assessments)
    assert all(a.evidence_level == "mock_demo" for a in validated.evidence_quality_assessments)


def test_grounded_observations_still_valid_with_quality(evidence_context):
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    known = {s.source_id for s in validated.evidence_sources}
    for obs in validated.grounded_observations:
        if obs.source_ids:
            assert set(obs.source_ids).issubset(known)


def test_disabled_agent_has_no_quality_assessments(evidence_context):
    evidence_context.config["retrieval_mode"] = "disabled"
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.evidence_quality_assessments == []


def test_no_live_network_in_agent_quality_path(evidence_context, monkeypatch):
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=AssertionError("live network blocked")),
    )
    evidence_context.config["retrieval_mode"] = "live_optional"
    service = EvidenceRetrievalService(Settings(retrieval_mode="live_optional"))
    service._pubmed.retrieve = lambda q, limit=10: [  # noqa: ARG005
        _pubmed_source(
            title="Randomized controlled trial",
            abstract="Human fasting hydration trial.",
        )
    ]
    service._clinical_trials.retrieve = lambda q, limit=10: [_trial_source()]  # noqa: ARG005
    out = ScientificEvidenceAgent(retrieval_service=service).run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert len(validated.evidence_quality_assessments) >= 1
    levels = {a.evidence_level for a in validated.evidence_quality_assessments}
    assert "registry_record" in levels or "randomized_controlled_trial" in levels
