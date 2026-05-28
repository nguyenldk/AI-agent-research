import importlib

import pytest
from fastapi.testclient import TestClient

from app.agents.constants import AGENT_FORMULA, AGENT_REPORT
from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE
from app.core.config import Settings


def test_main_imports_without_multipart(test_settings):
    import app.main as main_mod

    importlib.reload(main_mod)
    assert main_mod.app is not None


def test_testclient_phase1_run(test_settings, db_session):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)

    response = client.post("/api/runs")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["pipeline_version"] == "phase1"
    assert data["agents_executed"] == PHASE1_PIPELINE
    assert AGENT_FORMULA not in data["agents_executed"]
    assert AGENT_REPORT not in data["agents_executed"]


def test_post_runs_always_phase1_despite_env_phase2(test_settings, db_session, monkeypatch):
    """POST /api/runs must not honor PIPELINE_VERSION=phase2 in environment."""
    import app.core.config as config_mod
    import app.main as main_mod

    settings, _ = test_settings
    phase2_env = Settings(
        database_url=settings.database_url,
        project_root=settings.project_root,
        agent_mode="mock",
        pipeline_version="phase2",
        enable_pilot_upload=False,
    )
    monkeypatch.setattr(config_mod, "get_settings", lambda: phase2_env)

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)

    response = client.post("/api/runs")
    assert response.status_code == 200
    data = response.json()
    assert data["pipeline_version"] == "phase1"
    assert data["agents_executed"] == PHASE1_PIPELINE
    assert AGENT_FORMULA not in data["agents_executed"]
    assert AGENT_REPORT not in data["agents_executed"]


def test_post_phase2_runs_eight_agents(test_settings, db_session, monkeypatch):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)

    response = client.post("/api/runs/phase2")
    assert response.status_code == 200
    data = response.json()
    assert data["pipeline_version"] == "phase2"
    assert len(data["agents_executed"]) == 8
    assert data["agents_executed"] == PHASE2_PIPELINE
    assert AGENT_FORMULA in data["agents_executed"]
    assert AGENT_REPORT in data["agents_executed"]


def test_pilot_route_disabled_by_default(test_settings):
    import app.main as main_mod

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)
    assert client.post("/api/runs/x/pilot-upload").status_code == 404


def test_non_mock_mode_rejected(test_settings):
    from app.core.config import Settings

    settings, _ = test_settings
    with pytest.raises(NotImplementedError):
        Settings(
            database_url=settings.database_url,
            project_root=settings.project_root,
            agent_mode="llm",
            pipeline_version="phase1",
        ).validate_runtime()
