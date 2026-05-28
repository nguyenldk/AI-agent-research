"""Phase 6 regression — scoring and pipeline unchanged."""

from __future__ import annotations

import importlib

from fastapi.testclient import TestClient

from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE
from app.scoring.engine import compute_total_score
from app.scoring.weights import CANONICAL_WEIGHTS, SCORING_RUBRIC_VERSION


def test_canonical_weights_unchanged():
    assert SCORING_RUBRIC_VERSION == "canonical_v1"
    assert CANONICAL_WEIGHTS["evidence"] == 0.25
    assert abs(sum(CANONICAL_WEIGHTS.values()) - 1.0) < 1e-6


def test_total_score_formula_unchanged():
    dims = {
        "evidence": 80.0,
        "fasting_relevance": 70.0,
        "fasting_fit": 75.0,
        "safety": 90.0,
        "compliance": 85.0,
        "formulation": 80.0,
        "consumer_demand": 60.0,
    }
    expected = sum(CANONICAL_WEIGHTS[k] * dims[k] for k in CANONICAL_WEIGHTS)
    assert compute_total_score(dims) == round(expected, 2)


def test_phase1_endpoint_unchanged(test_settings, db_session, monkeypatch):
    import app.core.config as config_mod
    import app.main as main_mod

    settings, _ = test_settings
    monkeypatch.setattr(
        config_mod,
        "get_settings",
        lambda: settings.model_copy(update={"pipeline_version": "phase2"}),
    )
    importlib.reload(main_mod)
    client = TestClient(main_mod.app)
    data = client.post("/api/runs").json()
    assert data["pipeline_version"] == "phase1"
    assert data["agents_executed"] == PHASE1_PIPELINE


def test_phase2_eight_agents_with_quality_output(test_settings, db_session, monkeypatch):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)
    run = client.post("/api/runs/phase2").json()
    assert run["pipeline_version"] == "phase2"
    assert len(run["agents_executed"]) == 8
    assert run["agents_executed"] == PHASE2_PIPELINE

    evidence = client.get(
        f"/api/runs/{run['run_id']}/agents/scientific_evidence",
    ).json()["output"]
    assert len(evidence.get("evidence_quality_assessments", [])) >= 1
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    assert ranked.get("scoring_rubric_version") == "canonical_v1"
    assert len(ranked.get("ranked_ingredients", [])) >= 1
