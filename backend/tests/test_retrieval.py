"""Phase 4 evidence retrieval tests — no live network by default."""

from __future__ import annotations

import importlib
import urllib.request
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.retrieval.clinical_trials import (
    ClinicalTrialsRetriever,
    build_studies_search_url,
    extract_study_fields,
)
from app.retrieval.mock_sources import MockEvidenceRetriever
from app.retrieval.normalize import normalize_clinical_trial_study, normalize_pubmed_article
from app.retrieval.pubmed import PubMedRetriever, build_esearch_url, build_esummary_url
from app.retrieval.schemas import GroundedObservation, validate_grounding
from app.services.evidence_retrieval_service import EvidenceRetrievalService


def _settings(test_settings, **overrides):
    base, _ = test_settings
    return Settings(
        database_url=base.database_url,
        project_root=base.project_root,
        agent_mode=base.agent_mode,
        pipeline_version=base.pipeline_version,
        enable_pilot_upload=base.enable_pilot_upload,
        retrieval_mode=overrides.get("retrieval_mode", "mock"),
        retrieval_timeout_seconds=overrides.get("retrieval_timeout_seconds", 5.0),
    )


def test_mock_retrieval_labels_demo(test_settings):
    settings = _settings(test_settings, retrieval_mode="mock")
    result = EvidenceRetrievalService(settings).retrieve_for_ingredient("caffeine", limit=5)
    assert result.status == "ok"
    assert result.is_demo is True
    assert len(result.sources) >= 1
    assert all(s.is_mock for s in result.sources)
    assert all("[MOCK/DEMO]" in s.title for s in result.sources)
    assert result.dossier is not None
    assert result.dossier.is_demo is True


def test_disabled_retrieval_returns_empty(test_settings):
    settings = _settings(test_settings, retrieval_mode="disabled")
    result = EvidenceRetrievalService(settings).retrieve_for_ingredient("caffeine")
    assert result.status == "disabled"
    assert result.sources == []
    assert result.is_demo is False


def test_pubmed_esearch_url_construction():
    url = build_esearch_url("caffeine", retmax=5)
    assert "eutils.ncbi.nlm.nih.gov" in url
    assert "db=pubmed" in url
    assert "retmax=5" in url
    assert "caffeine" in url
    assert "fasting" in url


def test_pubmed_esummary_url_construction():
    url = build_esummary_url(["12345", "67890"])
    assert "esummary.fcgi" in url
    assert "id=12345%2C67890" in url or "id=12345,67890" in url


def test_clinical_trials_url_construction():
    url = build_studies_search_url("magnesium", page_size=7)
    assert "clinicaltrials.gov/api/v2/studies" in url
    assert "pageSize=7" in url
    assert "magnesium" in url
    assert "fasting" in url


def test_normalize_pubmed_and_clinical_trials():
    pubmed = normalize_pubmed_article(
        ingredient_query="caffeine",
        pmid="123",
        title="Test article",
        abstract="Abstract text",
        authors=["A Author"],
        journal="Test Journal",
        year=2022,
        doi="10.1/test",
        raw={"uid": "123"},
    )
    assert pubmed.source_id == "pubmed:123"
    assert pubmed.pmid == "123"
    assert pubmed.is_mock is False

    trial = normalize_clinical_trial_study(
        ingredient_query="caffeine",
        nct_id="NCT00000001",
        title="Trial title",
        summary="Summary",
        status="Recruiting",
        raw={"nct": "NCT00000001"},
    )
    assert trial.source_id == "clinical_trials:NCT00000001"
    assert trial.nct_id == "NCT00000001"


def test_citation_source_id_consistency(test_settings):
    settings = _settings(test_settings, retrieval_mode="mock")
    dossier = EvidenceRetrievalService(settings).retrieve_for_ingredient("caffeine").dossier
    assert dossier is not None
    known = {s.source_id for s in dossier.sources}
    for obs in dossier.observations:
        assert obs.source_ids
        assert set(obs.source_ids).issubset(known)


def test_grounding_validation_requires_sources():
    errors = validate_grounding(
        [],
        [GroundedObservation(observation_id="x", text="t", source_ids=[])],
        require_sources=True,
    )
    assert errors


def test_live_optional_uses_injected_fetchers_not_network(test_settings, monkeypatch):
    """live_optional must not call urllib.request.urlopen in unit tests."""
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=AssertionError("live network call blocked in unit tests")),
    )
    settings = _settings(test_settings, retrieval_mode="live_optional")
    service = EvidenceRetrievalService(settings)

    fake_pubmed = [
        normalize_pubmed_article(
            ingredient_query="caffeine",
            pmid="999",
            title="Injected",
            abstract=None,
            authors=[],
            journal="J",
            year=2020,
            doi=None,
            raw={},
        )
    ]
    fake_ct = [
        normalize_clinical_trial_study(
            ingredient_query="caffeine",
            nct_id="NCTINJECT01",
            title="Injected trial",
            summary="s",
            status="Completed",
            raw={},
        )
    ]
    service._pubmed.retrieve = lambda q, limit=10: fake_pubmed  # noqa: ARG005
    service._clinical_trials.retrieve = lambda q, limit=10: fake_ct  # noqa: ARG005

    result = service.retrieve_for_ingredient("caffeine")
    assert result.retrieval_mode == "live_optional"
    assert result.is_demo is False
    assert len(result.sources) == 2
    assert result.status == "ok"
    assert not any(s.is_mock for s in result.sources)


def test_pubmed_retriever_parse_only_no_urlopen(monkeypatch):
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=AssertionError("no network")),
    )

    def fake_fetch_json(url: str, *, timeout: float) -> dict:
        if "esearch.fcgi" in url:
            return {"esearchresult": {"idlist": ["1"]}}
        return {"result": {"uids": ["1"], "1": {"uid": "1", "title": "T", "pubdate": "2021"}}}

    monkeypatch.setattr("app.retrieval.pubmed._http_get_json", fake_fetch_json)
    retriever = PubMedRetriever()
    sources = retriever.retrieve("caffeine", limit=1)
    assert len(sources) == 1
    assert sources[0].source_id == "pubmed:1"


def test_clinical_trials_parse_sample(monkeypatch):
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=AssertionError("no network")),
    )
    sample = {
        "studies": [
            {
                "protocolSection": {
                    "identificationModule": {
                        "nctId": "NCT123",
                        "briefTitle": "Sample trial",
                    },
                    "statusModule": {"overallStatus": "Completed"},
                    "descriptionModule": {"briefSummary": "Summary text"},
                }
            }
        ]
    }
    retriever = ClinicalTrialsRetriever()
    retriever._fetch_json = lambda url, timeout=15: sample  # noqa: ARG005
    sources = retriever.retrieve("caffeine", limit=1)
    assert sources[0].nct_id == "NCT123"
    fields = extract_study_fields(sample["studies"][0])
    assert fields["nct_id"] == "NCT123"


def test_evidence_preview_endpoint_mock(test_settings, db_session, monkeypatch):
    import app.api.routes.evidence as evidence_mod
    import app.core.config as config_mod
    import app.main as main_mod

    settings = _settings(test_settings, retrieval_mode="mock")
    monkeypatch.setattr(config_mod, "get_settings", lambda: settings)
    importlib.reload(evidence_mod)
    importlib.reload(main_mod)
    main_mod.app.dependency_overrides[evidence_mod.get_settings] = lambda: settings
    client = TestClient(main_mod.app)

    response = client.get("/api/evidence/preview", params={"ingredient": "caffeine"})
    assert response.status_code == 200
    body = response.json()
    assert body["retrieval_mode"] == "mock"
    assert body["is_demo"] is True
    assert len(body["sources"]) >= 1


def test_evidence_preview_disabled(test_settings, db_session, monkeypatch):
    import app.api.routes.evidence as evidence_mod
    import app.core.config as config_mod
    import app.main as main_mod

    settings = _settings(test_settings, retrieval_mode="disabled")
    monkeypatch.setattr(config_mod, "get_settings", lambda: settings)
    importlib.reload(evidence_mod)
    importlib.reload(main_mod)
    main_mod.app.dependency_overrides[evidence_mod.get_settings] = lambda: settings
    client = TestClient(main_mod.app)

    response = client.get("/api/evidence/preview", params={"ingredient": "caffeine"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "disabled"
    assert body["sources"] == []


def test_mock_retriever_unit():
    sources = MockEvidenceRetriever().retrieve("green tea", limit=2)
    assert len(sources) == 2
    assert all(s.is_mock for s in sources)
    assert all(s.source_id for s in sources)
