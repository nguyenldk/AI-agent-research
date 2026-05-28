"""REG-V2 Batch C — shadow preview API (Phase 13)."""

from __future__ import annotations

import importlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.agents.constants import AGENT_EVIDENCE
from app.core.config import Settings
from app.db.models import IngredientScore
from app.scoring.evidence_v2 import BAND_MOCK_NOT_SCORED, BAND_PROHIBITED
from tests.golden_canonical_v1 import assert_no_v2_fields, load_phase2_golden, normalize_ranked_list, scores_by_id

pytest_plugins = ["tests.test_reg_v2_batch_a"]

pytestmark = [pytest.mark.golden, pytest.mark.evidence_v2]

WORKSPACE_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
PREVIEW_PATH = "/api/runs/{run_id}/evidence-v2-preview"


def _patch_get_settings(monkeypatch, settings: Settings, *, clear_cache: bool = False) -> None:
    import app.api.routes.evidence_v2_preview as preview_mod
    import app.api.routes.phase2 as phase2_mod
    import app.api.routes.runs as runs_mod
    import app.core.config as config_mod
    import app.orchestrator.runner as runner_mod

    if clear_cache and hasattr(config_mod.get_settings, "cache_clear"):
        config_mod.get_settings.cache_clear()

    def _settings() -> Settings:
        return settings

    for mod in (config_mod, runner_mod, runs_mod, phase2_mod, preview_mod):
        monkeypatch.setattr(mod, "get_settings", _settings)


@pytest.fixture
def preview_client(tmp_path, monkeypatch, request):
    """TestClient; enable_evidence_v2_preview from parametrize."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    preview_on = bool(getattr(request, "param", False))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / f"reg_v2_c_{'on' if preview_on else 'off'}.db"
    database_url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        enable_pilot_upload=False,
        enable_evidence_v2_preview=preview_on,
    )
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
        yield client, settings, Session, preview_on


@pytest.fixture
def phase2_run_id(preview_client):
    client, _, _, _ = preview_client
    return client.post("/api/runs/phase2").json()["run_id"]


def test_reg_v2_023_preview_disabled_by_default(preview_client):
    """REG-V2-023: preview endpoint returns 404 when flag false."""
    client, _, _, preview_on = preview_client
    assert preview_on is False
    run = client.post("/api/runs/phase2").json()
    res = client.get(f"/api/runs/{run['run_id']}/evidence-v2-preview")
    assert res.status_code == 404


def test_reg_v2_024_ranked_unchanged_when_preview_disabled(preview_client):
    """REG-V2-024: ranked API unchanged; no v2 fields when preview disabled."""
    client, _, _, _ = preview_client
    golden = load_phase2_golden()
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    actual = normalize_ranked_list(ranked["ranked_ingredients"])
    assert scores_by_id(actual) == scores_by_id(golden["ranked_ingredients"])
    assert_no_v2_fields(ranked)


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_025_preview_only_via_dedicated_endpoint(preview_client, phase2_run_id):
    """REG-V2-025: when enabled, preview on dedicated endpoint only; ranked has no v2."""
    client, _, _, preview_on = preview_client
    assert preview_on is True
    preview = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert preview.status_code == 200
    body = preview.json()
    assert body["preview_only"] is True
    assert len(body.get("ingredients", [])) >= 1
    ranked = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert_no_v2_fields(ranked)


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_026_preview_does_not_change_total_score(preview_client, phase2_run_id):
    """REG-V2-026: preview GET does not change total_score vs golden."""
    client, _, _, _ = preview_client
    golden = load_phase2_golden()
    ranked_before = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    ranked_after = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert scores_by_id(normalize_ranked_list(ranked_before["ranked_ingredients"])) == scores_by_id(
        golden["ranked_ingredients"]
    )
    assert scores_by_id(normalize_ranked_list(ranked_after["ranked_ingredients"])) == scores_by_id(
        golden["ranked_ingredients"]
    )


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_027_preview_does_not_change_ranking_order(preview_client, phase2_run_id):
    """REG-V2-027: preview GET does not change rank order."""
    client, _, _, _ = preview_client
    golden = load_phase2_golden()
    ranked_after = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    ids = [i["ingredient_id"] for i in ranked_after["ranked_ingredients"]]
    assert ids == golden["ranked_ingredient_ids"]


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_028_preview_does_not_persist_scores(preview_client, phase2_run_id):
    """REG-V2-028: IngredientScore rows unchanged after preview."""
    client, _, Session, _ = preview_client
    session = Session()
    try:
        before = {
            r.ingredient_id: float(r.total_score)
            for r in session.query(IngredientScore)
            .filter(IngredientScore.run_id == phase2_run_id, IngredientScore.rank.isnot(None))
            .all()
        }
        client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
        session.expire_all()
        after = {
            r.ingredient_id: float(r.total_score)
            for r in session.query(IngredientScore)
            .filter(IngredientScore.run_id == phase2_run_id, IngredientScore.rank.isnot(None))
            .all()
        }
        assert before == after
    finally:
        session.close()


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_029_mock_only_preview_null_band(preview_client):
    """REG-V2-029: mock-only run → null score in preview."""
    from app.scoring.evidence_v2 import compute_evidence_score_v2

    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            {
                "assessment_id": "q1",
                "ingredient_id": "caffeine",
                "source_id": "mock:1",
                "source_type": "other",
                "evidence_level": "mock_demo",
                "study_type": "mock_demo",
                "human_relevance": "low",
                "fasting_relevance": "low",
                "safety_relevance": "not_assessed",
                "directness": "registry_metadata_only",
                "confidence_score": 0.1,
                "limitations": [],
                "claim_safety_level": "mock_demo",
                "uncertainty_flags": ["mock_source"],
                "is_mock": True,
            }
        ],
        evidence_sources=[{"source_id": "mock:1", "is_mock": True}],
    )
    assert result.evidence_score_v2 is None
    assert result.band == BAND_MOCK_NOT_SCORED


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_030_ranked_backward_compat_separate_endpoint(preview_client, phase2_run_id):
    """REG-V2-030: ranked shape unchanged; preview is separate resource."""
    client, _, _, _ = preview_client
    ranked = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert "ranked_ingredients" in ranked
    assert "weights_used" in ranked
    assert "scoring_rubric_version" in ranked
    assert_no_v2_fields(ranked)
    assert client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview").status_code == 200


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_031_preview_disclaimer_flags(preview_client, phase2_run_id):
    """REG-V2-031: preview response includes non-ranking disclaimers."""
    client, _, _, _ = preview_client
    body = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview").json()
    assert body["affects_ranking"] is False
    assert body["affects_total_score"] is False
    assert body["affects_claims"] is False
    assert body["preview_only"] is True
    disc = body["scoring_disclaimer"].lower()
    assert "ranking" in disc or "total_score" in disc
    assert "not" in disc


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_032_exports_ignore_preview(preview_client, phase2_run_id):
    """REG-V2-032: report/dossiers/formulas do not reference v2 preview."""
    client, _, _, _ = preview_client
    client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    report = client.get(f"/api/runs/{phase2_run_id}/report")
    assert report.status_code == 200
    text = report.text.lower()
    assert "evidence_v2_preview" not in text
    assert "evidence_score_v2" not in text
    dossiers = client.get(f"/api/runs/{phase2_run_id}/dossiers").json()
    for d in dossiers.get("dossiers", [])[:3]:
        md = client.get(f"/api/runs/{phase2_run_id}/dossiers/{d['ingredient_id']}").text.lower()
        assert "evidence_score_v2" not in md
    formulas_res = client.get(f"/api/runs/{phase2_run_id}/formulas")
    assert formulas_res.status_code == 200
    blob = str(formulas_res.json()).lower()
    assert "evidence_score_v2" not in blob


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_033_missing_scientific_evidence_unavailable(preview_client, phase2_run_id):
    """REG-V2-033: missing agent output → unavailable, not zero scores."""
    client, _, _, _ = preview_client
    with patch("app.api.routes.evidence_v2_preview.Orchestrator") as mock_orch_cls:
        mock_orch_cls.return_value.get_agent_output.return_value = None
        res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert res.status_code == 200
    body = res.json()
    assert body["unavailable_reason"] == "scientific_evidence_output_missing"
    assert body["ingredients"] == []


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_034_prohibited_claim_blocked_in_preview(preview_client):
    """REG-V2-034: prohibited_claim → claim_blocked in preview API."""
    from app.services.evidence_v2_preview import build_evidence_v2_preview

    output = {
        "evidence_quality_assessments": [
            {
                "assessment_id": "q1",
                "ingredient_id": "caffeine",
                "source_id": "pubmed:1",
                "source_type": "pubmed",
                "evidence_level": "randomized_controlled_trial",
                "study_type": "randomized_controlled_trial",
                "human_relevance": "moderate",
                "fasting_relevance": "moderate",
                "safety_relevance": "not_assessed",
                "directness": "direct human outcome",
                "confidence_score": 0.5,
                "limitations": [],
                "claim_safety_level": "prohibited_claim",
                "uncertainty_flags": [],
                "is_mock": False,
            }
        ],
        "grounded_observations": [],
        "evidence_sources": [{"source_id": "pubmed:1", "is_mock": False}],
        "evidence_profiles": [{"ingredient_id": "caffeine"}],
    }
    preview = build_evidence_v2_preview("run-x", output)
    assert preview.ingredients[0].claim_blocked is True
    assert preview.ingredients[0].evidence_score_v2 == 0.0
    assert preview.ingredients[0].band == BAND_PROHIBITED


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_035_unsafe_therapeutic_review_in_preview(preview_client):
    """REG-V2-035: unsafe_therapeutic → claim_review_required and cap."""
    from app.services.evidence_v2_preview import build_evidence_v2_preview

    output = {
        "evidence_quality_assessments": [
            {
                "assessment_id": "q1",
                "ingredient_id": "caffeine",
                "source_id": "pubmed:1",
                "source_type": "pubmed",
                "evidence_level": "randomized_controlled_trial",
                "study_type": "randomized_controlled_trial",
                "human_relevance": "moderate",
                "fasting_relevance": "moderate",
                "safety_relevance": "not_assessed",
                "directness": "direct human outcome",
                "confidence_score": 0.55,
                "limitations": [],
                "claim_safety_level": "unsafe_therapeutic_claim",
                "uncertainty_flags": [],
                "is_mock": False,
            },
            {
                "assessment_id": "q2",
                "ingredient_id": "caffeine",
                "source_id": "pubmed:2",
                "source_type": "pubmed",
                "evidence_level": "human_clinical_study",
                "study_type": "clinical_trial",
                "human_relevance": "moderate",
                "fasting_relevance": "moderate",
                "safety_relevance": "not_assessed",
                "directness": "direct human outcome",
                "confidence_score": 0.5,
                "limitations": [],
                "claim_safety_level": "cautious_support",
                "uncertainty_flags": [],
                "is_mock": False,
            },
        ],
        "grounded_observations": [],
        "evidence_sources": [
            {"source_id": "pubmed:1", "is_mock": False, "pmid": "1"},
            {"source_id": "pubmed:2", "is_mock": False, "pmid": "2"},
        ],
        "evidence_profiles": [{"ingredient_id": "caffeine"}],
    }
    preview = build_evidence_v2_preview("run-x", output)
    ing = preview.ingredients[0]
    assert ing.claim_review_required is True
    assert ing.evidence_score_v2 is not None
    assert ing.evidence_score_v2 <= 25.0


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_036_metadata_not_strong_in_preview(preview_client):
    """REG-V2-036: registry/metadata cannot present as strong evidence."""
    from app.services.evidence_v2_preview import build_evidence_v2_preview

    output = {
        "evidence_quality_assessments": [
            {
                "assessment_id": "q1",
                "ingredient_id": "caffeine",
                "source_id": "reg:1",
                "source_type": "clinical_trials",
                "evidence_level": "registry_record",
                "study_type": "registry_listing",
                "human_relevance": "registry_only",
                "fasting_relevance": "low",
                "safety_relevance": "not_assessed",
                "directness": "registry_metadata_only",
                "confidence_score": 0.2,
                "limitations": [],
                "claim_safety_level": "metadata_only",
                "uncertainty_flags": ["metadata_only"],
                "is_mock": False,
            }
        ],
        "grounded_observations": [],
        "evidence_sources": [{"source_id": "reg:1", "is_mock": False}],
        "evidence_profiles": [{"ingredient_id": "caffeine"}],
    }
    preview = build_evidence_v2_preview("run-x", output)
    assert preview.ingredients[0].band != "strong_human_evidence"


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_037_preview_no_live_retrieval(preview_client, phase2_run_id):
    """REG-V2-037: preview route does not invoke live retrieval."""
    client, _, _, _ = preview_client
    with patch(
        "app.services.evidence_retrieval_service.EvidenceRetrievalService.retrieve_for_ingredient",
    ) as mock_ret:
        res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
        assert res.status_code == 200
        mock_ret.assert_not_called()


@pytest.mark.parametrize("preview_client", [True], indirect=True)
def test_reg_v2_038_preview_uses_compute_module_only(preview_client, phase2_run_id):
    """REG-V2-038: route delegates to compute_evidence_score_v2."""
    client, _, _, _ = preview_client
    with patch(
        "app.services.evidence_v2_preview.compute_evidence_score_v2",
        wraps=__import__("app.scoring.evidence_v2", fromlist=["compute_evidence_score_v2"]).compute_evidence_score_v2,
    ) as mock_compute:
        client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
        assert mock_compute.called
