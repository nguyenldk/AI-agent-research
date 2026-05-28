"""REG-V2 Batch A — canonical_v1 golden baseline regression (Phase 11).

Gate before any evidence_score_v2 implementation. See docs/testing/REG_V2_GOLDEN_BASELINE_PLAN.md
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.constants import AGENT_RANKING
from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE
from app.core.config import Settings
from app.db.models import IngredientScore
from app.scoring.weights import CANONICAL_WEIGHTS, SCORING_RUBRIC_VERSION
from tests.golden_canonical_v1 import (
    RANKED_ITEM_REQUIRED_KEYS,
    assert_no_v2_fields,
    load_phase1_golden,
    load_phase2_golden,
    normalize_ranked_list,
    scores_by_id,
)

pytestmark = pytest.mark.golden

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

# REG-V2-003: canonical dimension keys (not *_score suffixes in API weights_used).
EXPECTED_CANONICAL_WEIGHTS = {
    "evidence": 0.25,
    "fasting_relevance": 0.20,
    "fasting_fit": 0.15,
    "safety": 0.15,
    "compliance": 0.10,
    "formulation": 0.10,
    "consumer_demand": 0.05,
}


def _patch_get_settings(monkeypatch, settings: Settings, *, clear_cache: bool = False) -> None:
    """Patch get_settings on every module that imports it (pytest isolation)."""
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
def golden_baseline_client(tmp_path, monkeypatch):
    """TestClient with full project docs/seed CSV (deterministic mock pipeline)."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    seed_csv = WORKSPACE_ROOT / "docs" / "data" / "seed_ingredients.csv"
    assert seed_csv.is_file(), f"Missing seed CSV for golden tests: {seed_csv}"

    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / "golden_reg_v2.db"
    database_url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        enable_pilot_upload=False,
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
            seeds = ensure_seed_ingredients(bootstrap, settings)
            assert len(seeds) >= 12, (
                f"Golden baseline requires full seed CSV; got {len(seeds)} ingredients"
            )
        finally:
            bootstrap.close()
        yield client, settings, Session


def _assert_ranked_matches_golden(
    actual_items: list[dict],
    golden: dict,
    *,
    label: str,
) -> None:
    expected_items = golden["ranked_ingredients"]
    assert len(actual_items) == len(expected_items), (
        f"{label}: ranked count {len(actual_items)} != golden {len(expected_items)}"
    )

    # REG-V2-002: order
    actual_ids = [i["ingredient_id"] for i in actual_items]
    assert actual_ids == golden["ranked_ingredient_ids"], (
        f"{label}: ranked_ingredient_ids mismatch\n"
        f"  actual:   {actual_ids}\n"
        f"  expected: {golden['ranked_ingredient_ids']}"
    )

    # REG-V2-001: total_score per ingredient
    assert scores_by_id(actual_items) == scores_by_id(expected_items), (
        f"{label}: total_score map mismatch"
    )


def test_reg_v2_001_phase2_total_score_matches_golden(golden_baseline_client):
    """REG-V2-001: canonical_v1 total_score values match golden baseline (Phase 2)."""
    client, _, _ = golden_baseline_client
    golden = load_phase2_golden()
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    actual = normalize_ranked_list(ranked["ranked_ingredients"])
    _assert_ranked_matches_golden(actual, golden, label="phase2")


def test_reg_v2_002_phase1_ranked_order_matches_golden(golden_baseline_client):
    """REG-V2-002: ranked ingredient order matches golden baseline (Phase 1 ranking agent)."""
    client, _, _ = golden_baseline_client
    golden = load_phase1_golden()
    run = client.post("/api/runs").json()
    ranking = client.get(f"/api/runs/{run['run_id']}/agents/{AGENT_RANKING}").json()["output"]
    actual = normalize_ranked_list(ranking.get("ranked_ingredients", []))
    _assert_ranked_matches_golden(actual, golden, label="phase1")


def test_reg_v2_003_weights_used_match_canonical_v1(golden_baseline_client):
    """REG-V2-003: weights_used match canonical_v1 (dimension keys in weights_used)."""
    client, _, _ = golden_baseline_client
    golden = load_phase2_golden()
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    assert ranked["weights_used"] == dict(CANONICAL_WEIGHTS)
    assert ranked["weights_used"] == golden["weights_used"]
    assert ranked["weights_used"] == EXPECTED_CANONICAL_WEIGHTS


def test_reg_v2_004_scoring_rubric_version_canonical_v1(golden_baseline_client):
    """REG-V2-004: scoring_rubric_version remains canonical_v1."""
    client, _, _ = golden_baseline_client
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    assert ranked["scoring_rubric_version"] == SCORING_RUBRIC_VERSION == "canonical_v1"


def test_reg_v2_005_evidence_quality_does_not_affect_total_score(golden_baseline_client):
    """REG-V2-005: evidence_quality_assessments present but ingredient total_score unchanged vs golden."""
    client, _, Session = golden_baseline_client
    golden = load_phase2_golden()
    run = client.post("/api/runs/phase2").json()
    run_id = run["run_id"]

    evidence = client.get(f"/api/runs/{run_id}/agents/scientific_evidence").json()["output"]
    assessments = evidence.get("evidence_quality_assessments", [])
    assert len(assessments) >= 1, "Phase 6 quality assessments expected in mock pipeline"

    ranked = client.get(f"/api/runs/{run_id}/ranked").json()
    actual = normalize_ranked_list(ranked["ranked_ingredients"])
    assert scores_by_id(actual) == scores_by_id(golden["ranked_ingredients"])

    session = Session()
    try:
        rows = (
            session.query(IngredientScore)
            .filter(IngredientScore.run_id == run_id, IngredientScore.rank.isnot(None))
            .order_by(IngredientScore.rank)
            .all()
        )
        db_scores = {r.ingredient_id: round(float(r.total_score), 2) for r in rows}
        assert db_scores == scores_by_id(golden["ranked_ingredients"])
    finally:
        session.close()


def test_reg_v2_006_phase1_endpoint_runs_phase1_only(golden_baseline_client):
    """REG-V2-006: POST /api/runs runs Phase 1 only (six agents)."""
    client, _, _ = golden_baseline_client
    data = client.post("/api/runs").json()
    assert data["pipeline_version"] == "phase1"
    assert data["agents_executed"] == PHASE1_PIPELINE
    assert len(data["agents_executed"]) == 6


def test_reg_v2_007_phase2_endpoint_runs_phase2_only(golden_baseline_client):
    """REG-V2-007: POST /api/runs/phase2 runs Phase 2 only (eight agents)."""
    client, _, _ = golden_baseline_client
    data = client.post("/api/runs/phase2").json()
    assert data["pipeline_version"] == "phase2"
    assert data["agents_executed"] == PHASE2_PIPELINE
    assert len(data["agents_executed"]) == 8


def test_reg_v2_008_ranked_api_backward_compatible(golden_baseline_client):
    """REG-V2-008: GET /ranked response backward compatible; no required v2 fields."""
    client, _, _ = golden_baseline_client
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()

    assert ranked["run_id"] == run["run_id"]
    assert ranked["is_mock"] is True
    assert "ranked_ingredients" in ranked
    assert "weights_used" in ranked
    assert "scoring_rubric_version" in ranked

    for item in ranked["ranked_ingredients"]:
        assert RANKED_ITEM_REQUIRED_KEYS <= set(item.keys())
        assert "total_score" in item or "composite_score" in item
        # v1 client can parse without v2
        json.dumps({k: item[k] for k in item if "evidence_score_v2" not in k})


def test_reg_v2_009_no_v2_or_shadow_fields_in_ranked_response(golden_baseline_client):
    """REG-V2-009: No evidence_v2_preview or shadow score fields in ranked API."""
    client, _, _ = golden_baseline_client
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    assert_no_v2_fields(ranked)


def test_reg_v2_010_mock_mode_no_live_retrieval_llm_scraping_pilot(golden_baseline_client):
    """REG-V2-010: Default mock tests do not require live retrieval, LLM, scraping, or pilot."""
    client, settings, _ = golden_baseline_client
    assert settings.agent_mode == "mock"
    assert settings.retrieval_mode == "mock"
    assert settings.enable_pilot_upload is False

    assert client.post("/api/runs/x/pilot-upload").status_code == 404

    run = client.post("/api/runs").json()
    assert run["status"] == "completed"
    assert run["agent_mode"] == "mock"
