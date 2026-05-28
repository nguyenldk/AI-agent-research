"""Phase 5 — Scientific Evidence Agent grounding tests."""

from __future__ import annotations

import urllib.request
from unittest.mock import MagicMock

import pytest

from app.agents.discovery_agent import IngredientDiscoveryAgent
from app.agents.evidence_agent import ScientificEvidenceAgent
from app.agents.evidence_grounding import (
    build_grounded_observations,
    find_prohibited_claims,
    validate_agent_grounding,
)
from app.core.config import Settings
from app.retrieval.mock_sources import MockEvidenceRetriever
from app.retrieval.normalize import normalize_pubmed_article
from app.retrieval.schemas import EvidenceSource
from app.schemas.agents.evidence import EvidenceOutput
from app.services.evidence_retrieval_service import EvidenceRetrievalService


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


def test_scientific_evidence_mock_retrieval_mode(evidence_context):
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.retrieval_mode == "mock"
    assert validated.retrieval_status == "mock"
    assert len(validated.evidence_sources) >= 1
    assert all(s.is_mock for s in validated.evidence_sources)
    assert len(validated.grounded_observations) >= 1
    assert all(o.is_mock for o in validated.grounded_observations)
    assert all("[MOCK/DEMO]" in o.statement for o in validated.grounded_observations)


def test_scientific_evidence_disabled_retrieval_mode(evidence_context):
    evidence_context.config["retrieval_mode"] = "disabled"
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.retrieval_mode == "disabled"
    assert validated.retrieval_status == "disabled"
    assert validated.evidence_sources == []
    for obs in validated.grounded_observations:
        assert obs.observation_type == "uncertainty"
        assert obs.source_ids == []
        assert "not assessed" in obs.statement.lower()


def test_scientific_evidence_no_live_network(evidence_context, monkeypatch):
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=AssertionError("live network blocked")),
    )
    evidence_context.config["retrieval_mode"] = "live_optional"
    service = EvidenceRetrievalService(Settings(retrieval_mode="live_optional"))
    fake = [
        normalize_pubmed_article(
            ingredient_query="Sodium chloride",
            pmid="42",
            title="Screening record",
            abstract=None,
            authors=[],
            journal="J",
            year=2020,
            doi=None,
            raw={},
        )
    ]
    service._pubmed.retrieve = lambda q, limit=10: fake  # noqa: ARG005
    service._clinical_trials.retrieve = lambda q, limit=10: []  # noqa: ARG005

    out = ScientificEvidenceAgent(retrieval_service=service).run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.retrieval_mode == "live_optional"
    assert not any(s.is_mock for s in validated.evidence_sources)
    for obs in validated.grounded_observations:
        if obs.source_ids:
            known = {s.source_id for s in validated.evidence_sources}
            assert set(obs.source_ids).issubset(known)


def test_grounded_observations_reference_valid_source_ids():
    sources = MockEvidenceRetriever().retrieve("caffeine", limit=2)
    obs = build_grounded_observations(
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="mock",
        retrieval_status="ok",
        sources=sources,
        is_demo=True,
    )
    known = {s.source_id for s in sources}
    for o in obs:
        if o["source_ids"]:
            assert set(o["source_ids"]).issubset(known)


def test_missing_source_id_validation_fails():
    sources = MockEvidenceRetriever().retrieve("tea", limit=1)
    obs = [
        {
            "observation_id": "bad",
            "observation_type": "fasting_relevance",
            "statement": "Conservative screening note.",
            "source_ids": ["nonexistent:source"],
        }
    ]
    errors = validate_agent_grounding(sources, obs, retrieval_mode="mock")
    assert any("unknown source_ids" in e for e in errors)


def test_prohibited_claims_detected():
    assert find_prohibited_claims("This ingredient cures diabetes.")
    assert find_prohibited_claims("Guaranteed weight loss results.")
    assert not find_prohibited_claims("Conservative fasting-context screening only.")


def test_no_prohibited_claims_in_mock_agent_output(evidence_context):
    out = ScientificEvidenceAgent().run(evidence_context)
    for obs in out.get("grounded_observations", []):
        assert not find_prohibited_claims(obs["statement"])
    for profile in out.get("evidence_profiles", []):
        for ba in profile.get("benefit_assessments", []):
            assert not find_prohibited_claims(ba["summary"])
