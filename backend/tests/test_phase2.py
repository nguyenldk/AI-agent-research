import importlib

import pytest
from fastapi.testclient import TestClient

from app.agents.constants import AGENT_FORMULA, AGENT_REPORT
from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE, get_pipeline_for_version
from app.core.config import Settings
from app.db.models import FormulaVersion, IngredientDossier, ResearchReport
from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
from app.orchestrator.runner import Orchestrator


def test_phase1_still_six_agents():
    assert len(PHASE1_PIPELINE) == 6
    assert AGENT_FORMULA not in PHASE1_PIPELINE
    assert AGENT_REPORT not in PHASE1_PIPELINE


def test_phase2_pipeline_eight_agents():
    assert len(PHASE2_PIPELINE) == 8
    assert PHASE2_PIPELINE[-2] == AGENT_FORMULA
    assert PHASE2_PIPELINE[-1] == AGENT_REPORT


def test_phase2_run_generates_artifacts(db_session, test_settings):
    settings, _ = test_settings
    phase2 = Settings(
        database_url=settings.database_url,
        project_root=settings.project_root,
        agent_mode="mock",
        pipeline_version="phase2",
        enable_pilot_upload=False,
    )
    ensure_product_brief(db_session, phase2)
    ensure_seed_ingredients(db_session, phase2)

    orch = Orchestrator(db_session, phase2)
    run = orch.create_run()
    run = orch.execute_pipeline(run.id)

    assert run.status == "completed"
    assert len(run.executions) == 8
    assert {ex.agent_name for ex in run.executions} == set(PHASE2_PIPELINE)

    formulas = db_session.query(FormulaVersion).filter(FormulaVersion.run_id == run.id).all()
    assert len(formulas) >= 1

    dossiers = db_session.query(IngredientDossier).filter(IngredientDossier.run_id == run.id).all()
    assert len(dossiers) >= 1
    assert "[MOCK/DEMO]" in dossiers[0].markdown or "Mock/demo" in dossiers[0].markdown

    report = db_session.query(ResearchReport).filter(ResearchReport.run_id == run.id).first()
    assert report is not None
    assert "[MOCK/DEMO]" in report.markdown
    assert "Executive Summary" in report.markdown
    assert report.is_mock is True


def test_phase2_api_endpoints(test_settings, db_session, monkeypatch):
    import app.main as main_mod

    settings, _ = test_settings
    import app.core.config as config_mod

    phase2 = Settings(
        database_url=settings.database_url,
        project_root=settings.project_root,
        agent_mode="mock",
        pipeline_version="phase2",
        enable_pilot_upload=False,
    )
    monkeypatch.setattr(config_mod, "get_settings", lambda: phase2)

    importlib.reload(main_mod)
    client = TestClient(main_mod.app)

    r = client.post("/api/runs/phase2")
    assert r.status_code == 200
    data = r.json()
    assert data["pipeline_version"] == "phase2"
    assert len(data["agents_executed"]) == 8
    assert AGENT_REPORT in data["agents_executed"]
    run_id = data["run_id"]

    ranked = client.get(f"/api/runs/{run_id}/ranked")
    assert ranked.status_code == 200
    ranked_body = ranked.json()
    assert ranked_body["is_mock"] is True
    assert ranked_body["scoring_rubric_version"] == "canonical_v1"
    assert ranked_body["weights_used"]["evidence"] == 0.25
    assert len(ranked_body["ranked_ingredients"]) >= 1
    first = ranked_body["ranked_ingredients"][0]
    assert "dimension_scores" in first
    assert "total_score" in first or "composite_score" in first

    formulas = client.get(f"/api/runs/{run_id}/formulas")
    assert formulas.status_code == 200
    assert len(formulas.json()["formulas"]) >= 1

    dossiers = client.get(f"/api/runs/{run_id}/dossiers")
    assert dossiers.status_code == 200
    assert len(dossiers.json()["dossiers"]) >= 1

    iid = dossiers.json()["dossiers"][0]["ingredient_id"]
    dossier_md = client.get(f"/api/runs/{run_id}/dossiers/{iid}")
    assert dossier_md.status_code == 200
    assert "Mock/demo" in dossier_md.text or "[MOCK/DEMO]" in dossier_md.text

    report_md = client.get(f"/api/runs/{run_id}/report")
    assert report_md.status_code == 200
    assert "Executive Summary" in report_md.text
    assert "[MOCK/DEMO]" in report_md.text


def test_no_llm_imports_in_agents():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "app" / "agents"
    forbidden = ("openai", "anthropic", "langchain", "litellm")
    for path in root.glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        for word in forbidden:
            assert word not in text, f"{path.name} mentions {word}"
