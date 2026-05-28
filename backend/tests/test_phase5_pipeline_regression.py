"""Phase 5 regression — Phase 1/2/4 behaviours unchanged."""

from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE
from app.scoring.weights import CANONICAL_WEIGHTS, SCORING_RUBRIC_VERSION


def test_canonical_weights_unchanged():
    assert SCORING_RUBRIC_VERSION == "canonical_v1"
    assert abs(sum(CANONICAL_WEIGHTS.values()) - 1.0) < 1e-6


def test_phase1_endpoint_still_phase1_only(test_settings, db_session, monkeypatch):
    import app.core.config as config_mod
    import app.main as main_mod

    settings, _ = test_settings
    phase2_env = settings.model_copy(update={"pipeline_version": "phase2"})
    monkeypatch.setattr(config_mod, "get_settings", lambda: phase2_env)
    importlib.reload(main_mod)
    client = TestClient(main_mod.app)

    response = client.post("/api/runs")
    assert response.status_code == 200
    data = response.json()
    assert data["pipeline_version"] == "phase1"
    assert data["agents_executed"] == PHASE1_PIPELINE


def test_phase2_endpoint_eight_agents(test_settings, db_session, monkeypatch):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)
    response = client.post("/api/runs/phase2")
    assert response.status_code == 200
    data = response.json()
    assert data["pipeline_version"] == "phase2"
    assert len(data["agents_executed"]) == 8
    assert data["agents_executed"] == PHASE2_PIPELINE


def test_phase2_artifacts_and_evidence_grounding(test_settings, db_session, monkeypatch):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)
    run = client.post("/api/runs/phase2").json()
    run_id = run["run_id"]

    ranked = client.get(f"/api/runs/{run_id}/ranked")
    assert ranked.status_code == 200
    assert len(ranked.json()) >= 1

    formulas = client.get(f"/api/runs/{run_id}/formulas")
    assert formulas.status_code == 200

    dossiers = client.get(f"/api/runs/{run_id}/dossiers")
    assert dossiers.status_code == 200

    report = client.get(f"/api/runs/{run_id}/report")
    assert report.status_code == 200

    evidence_out = client.get(f"/api/runs/{run_id}/agents/scientific_evidence")
    assert evidence_out.status_code == 200
    payload = evidence_out.json()
    output = payload.get("output", payload)
    assert output.get("retrieval_mode") == "mock"
    assert len(output.get("grounded_observations", [])) >= 1


def test_evidence_preview_still_works(test_settings, db_session, monkeypatch):
    import app.api.routes.evidence as evidence_mod
    import app.core.config as config_mod
    import app.main as main_mod

    settings, _ = test_settings
    monkeypatch.setattr(config_mod, "get_settings", lambda: settings)
    importlib.reload(evidence_mod)
    importlib.reload(main_mod)
    main_mod.app.dependency_overrides[evidence_mod.get_settings] = lambda: settings
    client = TestClient(main_mod.app)

    response = client.get("/api/evidence/preview", params={"ingredient": "caffeine"})
    assert response.status_code == 200
    assert response.json()["retrieval_mode"] == "mock"
