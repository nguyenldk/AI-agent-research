"""Phase 19 — Real Retrieval MVP productisation tests (RET-001–RET-015)."""

from __future__ import annotations

import importlib
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.agents.discovery_agent import IngredientDiscoveryAgent
from app.agents.evidence_agent import ScientificEvidenceAgent
from app.agents.evidence_grounding import build_grounded_observations
from app.agents.evidence_quality import assess_source_quality
from app.core.config import Settings
from app.retrieval.normalize import normalize_clinical_trial_study, normalize_pubmed_article
from app.schemas.agents.evidence import EvidenceOutput
from app.services.evidence_retrieval_service import EvidenceRetrievalService
from tests.golden_canonical_v1 import (
    assert_no_v2_fields,
    load_phase2_golden,
    normalize_ranked_list,
    scores_by_id,
)
from tests.test_reg_v2_batch_a import WORKSPACE_ROOT, _patch_get_settings

ENV_EXAMPLE = Path(__file__).resolve().parents[1] / ".env.example"
RETRIEVAL_MODULES = (
    Path(__file__).resolve().parents[1] / "app" / "retrieval",
    Path(__file__).resolve().parents[1] / "app" / "services" / "evidence_retrieval_service.py",
    Path(__file__).resolve().parents[1] / "app" / "agents" / "evidence_agent.py",
)
FORBIDDEN_SCRAPING = ("beautifulsoup", "bs4", "playwright", "scrapy")
FORBIDDEN_LLM = ("openai", "anthropic", "vertexai", "langchain")


def _live_pubmed_fixture(query: str, limit: int = 10):  # noqa: ARG001
    return [
        normalize_pubmed_article(
            ingredient_query=query,
            pmid="9990001",
            title="Screening record for tests",
            abstract=None,
            authors=[],
            journal="J",
            year=2022,
            doi=None,
            raw={},
        )
    ]


def _live_ct_fixture(query: str, limit: int = 10):  # noqa: ARG001
    return [
        normalize_clinical_trial_study(
            ingredient_query=query,
            nct_id="NCT99900001",
            title="Registry listing",
            summary="Registry summary",
            status="Recruiting",
            raw={},
        )
    ]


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


def test_ret_001_default_retrieval_mode_is_mock():
    """RET-001: default Settings and .env.example use mock."""
    assert Settings().retrieval_mode == "mock"
    text = ENV_EXAMPLE.read_text(encoding="utf-8")
    assert "RETRIEVAL_MODE=mock" in text


def test_ret_002_mock_mode_no_live_adapters(monkeypatch):
    """RET-002: mock mode uses mock retriever only."""
    pubmed_called = {"n": 0}
    ct_called = {"n": 0}

    def _pubmed(*_a, **_k):
        pubmed_called["n"] += 1
        return []

    def _ct(*_a, **_k):
        ct_called["n"] += 1
        return []

    service = EvidenceRetrievalService(Settings(retrieval_mode="mock"))
    monkeypatch.setattr(service._pubmed, "retrieve", _pubmed)
    monkeypatch.setattr(service._clinical_trials, "retrieve", _ct)
    result = service.retrieve_for_ingredient("caffeine", limit=3)
    assert result.retrieval_mode == "mock"
    assert all(s.is_mock for s in result.sources)
    assert pubmed_called["n"] == 0
    assert ct_called["n"] == 0

    service_live = EvidenceRetrievalService(Settings(retrieval_mode="live_optional"))
    monkeypatch.setattr(service_live._pubmed, "retrieve", _live_pubmed_fixture)
    monkeypatch.setattr(service_live._clinical_trials, "retrieve", _live_ct_fixture)
    live_result = service_live.retrieve_for_ingredient("caffeine", limit=4)
    assert live_result.retrieval_mode == "live_optional"
    assert live_result.is_demo is False
    assert any(not s.is_mock for s in live_result.sources)


def test_ret_003_failed_live_returns_uncertainty_not_invented(evidence_context, monkeypatch):
    """RET-003: adapter failures yield uncertainty, no fabricated PMIDs."""
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        MagicMock(side_effect=urllib.error.URLError("blocked")),
    )
    evidence_context.config["retrieval_mode"] = "live_optional"
    service = EvidenceRetrievalService(Settings(retrieval_mode="live_optional"))
    service._pubmed.retrieve = MagicMock(side_effect=urllib.error.URLError("fail"))
    service._clinical_trials.retrieve = MagicMock(side_effect=urllib.error.URLError("fail"))

    out = ScientificEvidenceAgent(retrieval_service=service).run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.retrieval_mode == "live_optional"
    assert validated.evidence_sources == []
    uncertainty = [
        o for o in validated.grounded_observations if o.observation_type == "uncertainty"
    ]
    assert len(uncertainty) >= 1


def test_ret_004_clinical_trials_registry_metadata_only():
    """RET-004: registry records labelled metadata-only."""
    source = normalize_clinical_trial_study(
        ingredient_query="caffeine",
        nct_id="NCT00000001",
        title="Trial",
        summary="Registry",
        status="Recruiting",
        raw={},
    )
    assessment = assess_source_quality(
        source,
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="live_optional",
    )
    assert assessment["evidence_level"] == "registry_record"
    assert assessment["claim_safety_level"] == "metadata_only"
    assert "metadata_only" in assessment["uncertainty_flags"]


def test_ret_005_pubmed_screening_not_strong_proof():
    """RET-005: PubMed without abstract is metadata-only screening."""
    source = normalize_pubmed_article(
        ingredient_query="caffeine",
        pmid="1",
        title="Hydration study",
        abstract=None,
        authors=[],
        journal="J",
        year=2021,
        doi=None,
        raw={},
    )
    assessment = assess_source_quality(
        source,
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="live_optional",
    )
    assert assessment["evidence_level"] != "strong_human_evidence"
    assert assessment["claim_safety_level"] == "metadata_only"
    assert "metadata_only" in assessment["uncertainty_flags"]


def _patch_live_adapters(monkeypatch) -> None:
    import app.services.evidence_retrieval_service as svc_mod

    _orig = svc_mod.EvidenceRetrievalService.__init__

    def _init(self, settings_obj, *a, **kw):
        _orig(self, settings_obj, *a, **kw)
        self._pubmed.retrieve = _live_pubmed_fixture
        self._clinical_trials.retrieve = _live_ct_fixture

    monkeypatch.setattr(svc_mod.EvidenceRetrievalService, "__init__", _init)


def _run_phase2_ranked(tmp_path, monkeypatch, *, retrieval_mode: str) -> dict:
    """Full pipeline run with isolated DB (AUTH-008 pattern)."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / f"ret_{retrieval_mode.replace('-', '_')}.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    database_url = f"sqlite:///{db_path.as_posix()}"
    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode=retrieval_mode,
        enable_pilot_upload=False,
    )
    if retrieval_mode == "live_optional":
        _patch_live_adapters(monkeypatch)
    _patch_get_settings(monkeypatch, settings, clear_cache=True)
    _alembic_upgrade(database_url)
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session_mod, "engine", engine)
    monkeypatch.setattr(db_session_mod, "SessionLocal", Session)
    import app.main as main_mod

    importlib.reload(main_mod)
    _patch_get_settings(monkeypatch, settings, clear_cache=False)
    with TestClient(main_mod.app) as client:
        bootstrap = Session()
        try:
            ensure_product_brief(bootstrap, settings)
            ensure_seed_ingredients(bootstrap, settings)
        finally:
            bootstrap.close()
        run = client.post("/api/runs/phase2").json()
        ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
        assert ranked["scoring_rubric_version"] == "canonical_v1"
        return ranked


def test_ret_006_live_retrieval_does_not_change_total_score(tmp_path, monkeypatch):
    """RET-006: mock vs live_optional (mocked) produce identical total_score map."""
    golden = load_phase2_golden()
    golden_scores = scores_by_id(golden["ranked_ingredients"])
    mock_ranked = _run_phase2_ranked(tmp_path, monkeypatch, retrieval_mode="mock")
    live_ranked = _run_phase2_ranked(tmp_path, monkeypatch, retrieval_mode="live_optional")
    mock_scores = scores_by_id(normalize_ranked_list(mock_ranked["ranked_ingredients"]))
    live_scores = scores_by_id(normalize_ranked_list(live_ranked["ranked_ingredients"]))
    assert mock_scores == golden_scores
    assert live_scores == golden_scores
    assert mock_scores == live_scores


def test_ret_007_live_retrieval_does_not_change_rank_order(tmp_path, monkeypatch):
    """RET-007: rank order unchanged between mock and live_optional."""
    golden = load_phase2_golden()
    mock_ranked = _run_phase2_ranked(tmp_path, monkeypatch, retrieval_mode="mock")
    live_ranked = _run_phase2_ranked(tmp_path, monkeypatch, retrieval_mode="live_optional")
    mock_ids = [i["ingredient_id"] for i in mock_ranked["ranked_ingredients"]]
    live_ids = [i["ingredient_id"] for i in live_ranked["ranked_ingredients"]]
    assert mock_ids == golden["ranked_ingredient_ids"]
    assert live_ids == golden["ranked_ingredient_ids"]


def test_ret_008_ranked_api_unchanged_with_live_optional(tmp_path, monkeypatch):
    """RET-008: /ranked schema unchanged; no retrieval fields in payload."""
    ranked = _run_phase2_ranked(tmp_path, monkeypatch, retrieval_mode="live_optional")
    assert_no_v2_fields(ranked)
    payload = str(ranked).lower()
    assert "retrieval_mode" not in payload
    assert "live_source" not in payload


def test_ret_010_integration_tests_opt_in():
    """RET-010: integration marker excluded by default addopts."""
    ini = Path(__file__).resolve().parents[1] / "pytest.ini"
    assert "not integration" in ini.read_text(encoding="utf-8")
    assert os.environ.get("RUN_LIVE_RETRIEVAL_TESTS", "") != "1"


def test_ret_011_no_scraping_libraries():
    """RET-011: retrieval path has no scraping library imports."""
    for path in RETRIEVAL_MODULES:
        if path.is_file():
            text = path.read_text(encoding="utf-8").lower()
            for lib in FORBIDDEN_SCRAPING:
                assert lib not in text, f"Forbidden scraping ref {lib!r} in {path}"
        elif path.is_dir():
            for py in path.rglob("*.py"):
                text = py.read_text(encoding="utf-8").lower()
                for lib in FORBIDDEN_SCRAPING:
                    assert lib not in text, f"Forbidden scraping ref {lib!r} in {py}"


def test_ret_012_no_llm_in_retrieval_path():
    """RET-012: no LLM client usage in retrieval modules."""
    for path in RETRIEVAL_MODULES:
        files = [path] if path.is_file() else list(path.rglob("*.py"))
        for py in files:
            text = py.read_text(encoding="utf-8").lower()
            for lib in FORBIDDEN_LLM:
                assert lib not in text, f"Forbidden LLM ref {lib!r} in {py}"


def test_ret_013_timeout_handling(monkeypatch):
    """RET-013: slow retriever surfaces error without hanging."""

    def _slow(*_a, **_k):
        time.sleep(2.0)
        return []

    service = EvidenceRetrievalService(
        Settings(retrieval_mode="live_optional", retrieval_timeout_seconds=0.01),
    )
    monkeypatch.setattr(service._pubmed, "retrieve", _slow)
    monkeypatch.setattr(service._clinical_trials, "retrieve", lambda *_a, **_k: [])
    start = time.monotonic()
    result = service.retrieve_for_ingredient("caffeine", limit=2)
    elapsed = time.monotonic() - start
    assert elapsed < 5.0
    assert result.status == "error" or result.errors


def test_ret_014_empty_live_result_handled(evidence_context, monkeypatch):
    """RET-014: empty adapters → uncertainty, no synthetic sources."""
    evidence_context.config["retrieval_mode"] = "live_optional"
    service = EvidenceRetrievalService(Settings(retrieval_mode="live_optional"))
    service._pubmed.retrieve = lambda q, limit=10: []  # noqa: ARG005
    service._clinical_trials.retrieve = lambda q, limit=10: []  # noqa: ARG005
    out = ScientificEvidenceAgent(retrieval_service=service).run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.evidence_sources == []
    assert any(o.observation_type == "uncertainty" for o in validated.grounded_observations)
    summary = validated.retrieval_product_summary
    assert summary is not None
    assert summary.has_empty_retrieval is True


def test_ret_015_source_ids_stable():
    """RET-015: normalized source_id format is deterministic."""
    pubmed = normalize_pubmed_article(
        ingredient_query="caffeine",
        pmid="42",
        title="T",
        abstract=None,
        authors=[],
        journal="J",
        year=2020,
        doi=None,
        raw={},
    )
    trial = normalize_clinical_trial_study(
        ingredient_query="caffeine",
        nct_id="NCT1",
        title="T",
        summary="S",
        status="Open",
        raw={},
    )
    assert pubmed.source_id == "pubmed:42"
    assert trial.source_id == "clinical_trials:NCT1"
    sources = [pubmed, trial]
    obs = build_grounded_observations(
        ingredient_id="caffeine",
        ingredient_name="Caffeine",
        retrieval_mode="live_optional",
        retrieval_status="ok",
        sources=sources,
        is_demo=False,
    )
    known = {s.source_id for s in sources}
    for o in obs:
        if o["source_ids"]:
            assert set(o["source_ids"]).issubset(known)


def test_ret_agent_output_includes_product_summary(evidence_context):
    """Phase 19: agent persists retrieval_product_summary and retrieval_errors keys."""
    out = ScientificEvidenceAgent().run(evidence_context)
    validated = EvidenceOutput.model_validate(out)
    assert validated.retrieval_product_summary is not None
    assert validated.retrieval_product_summary.retrieval_mode == "mock"
    assert len(validated.retrieval_product_summary.screening_disclaimers) >= 4
