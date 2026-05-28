from app.agents.constants import AGENT_FORMULA, AGENT_REPORT
from app.agents.registry import PHASE1_PIPELINE, PHASE2_PIPELINE, get_pipeline_for_version
from app.core.config import Settings
from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
from app.orchestrator.runner import Orchestrator


def test_phase1_pipeline_excludes_formula():
    assert AGENT_FORMULA not in get_pipeline_for_version("phase1")
    assert len(get_pipeline_for_version("phase1")) == 6


def test_phase2_pipeline_includes_formula_and_report():
    p2 = get_pipeline_for_version("phase2")
    assert AGENT_FORMULA in p2
    assert p2[-1] == AGENT_REPORT
    assert len(p2) == 8


def test_default_pipeline_completes_six_agents(db_session, test_settings):
    settings, _ = test_settings
    ensure_product_brief(db_session, settings)
    ensure_seed_ingredients(db_session, settings)

    orch = Orchestrator(db_session, settings)
    run = orch.create_run()
    run = orch.execute_pipeline(run.id)

    assert run.status == "completed"
    assert len(run.executions) == 6
    assert {ex.agent_name for ex in run.executions} == set(PHASE1_PIPELINE)

    summary = orch.get_run_summary(run.id)
    assert summary["formulas"] == []
    assert len(summary["top_ranked"]) >= 1


def test_phase2_only_when_configured(db_session, test_settings):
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

    assert len(run.executions) == 8
    assert {ex.agent_name for ex in run.executions} == set(PHASE2_PIPELINE)
