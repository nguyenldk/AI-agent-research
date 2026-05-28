"""REG-V2 Batch E — runtime export guard enforcement (Phase 15)."""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.compliance.export_claim_guard import validate_customer_facing_artifact
from app.core.config import Settings
from app.db.models import IngredientDossier, IngredientScore, ResearchReport
from app.schemas.export_claim_guard import ExportArtifact
from tests.golden_canonical_v1 import assert_no_v2_fields, load_phase2_golden, normalize_ranked_list, scores_by_id

pytest_plugins = ["tests.test_reg_v2_batch_a"]

pytestmark = [pytest.mark.golden, pytest.mark.export_claim_guard_runtime]

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
ENV_EXAMPLE = WORKSPACE_ROOT / "backend" / ".env.example"


def _patch_get_settings(monkeypatch, settings: Settings, *, clear_cache: bool = False) -> None:
    import app.api.routes.evidence_v2_preview as preview_mod
    import app.api.routes.phase2 as phase2_mod
    import app.api.routes.runs as runs_mod
    import app.core.config as config_mod
    import app.orchestrator.runner as runner_mod
    import app.services.export_guard_enforcement as enforcement_mod

    if clear_cache and hasattr(config_mod.get_settings, "cache_clear"):
        config_mod.get_settings.cache_clear()

    def _settings() -> Settings:
        return settings

    for mod in (config_mod, runner_mod, runs_mod, phase2_mod, preview_mod, enforcement_mod):
        monkeypatch.setattr(mod, "get_settings", _settings)


@pytest.fixture
def runtime_guard_client(tmp_path, monkeypatch, request):
    """TestClient; param=False/off, True/on, or (guards_on, preview_on) tuple."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    param = getattr(request, "param", False)
    if isinstance(param, tuple):
        guards_on, preview_on = bool(param[0]), bool(param[1])
    else:
        guards_on = bool(param)
        preview_on = False
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / f"reg_v2_e_{'on' if guards_on else 'off'}.db"
    database_url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        enable_pilot_upload=False,
        enable_evidence_v2_preview=preview_on,
        enable_export_claim_guards=guards_on,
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
        yield client, settings, Session, guards_on, preview_on


@pytest.fixture
def phase2_run_id(runtime_guard_client):
    client, _, _, _, _ = runtime_guard_client
    return client.post("/api/runs/phase2").json()["run_id"]


def test_reg_v2_065_export_claim_guards_default_false():
    """REG-V2-065: ENABLE_EXPORT_CLAIM_GUARDS defaults false."""
    settings = Settings(project_root=WORKSPACE_ROOT)
    assert settings.enable_export_claim_guards is False
    example = ENV_EXAMPLE.read_text(encoding="utf-8")
    assert "ENABLE_EXPORT_CLAIM_GUARDS=false" in example


def test_reg_v2_066_routes_unchanged_when_guards_disabled(runtime_guard_client, phase2_run_id):
    """REG-V2-066: disabled mode — report/dossier/formula unchanged (no guard headers)."""
    client, settings, _, guards_on, _ = runtime_guard_client
    assert guards_on is False
    report = client.get(f"/api/runs/{phase2_run_id}/report")
    assert report.status_code == 200
    assert "X-Export-Guard-Enabled" not in report.headers
    dossiers = client.get(f"/api/runs/{phase2_run_id}/dossiers").json()
    first_id = dossiers["dossiers"][0]["ingredient_id"]
    dossier = client.get(f"/api/runs/{phase2_run_id}/dossiers/{first_id}")
    assert dossier.status_code == 200
    assert "X-Export-Guard-Enabled" not in dossier.headers
    formulas = client.get(f"/api/runs/{phase2_run_id}/formulas")
    assert formulas.status_code == 200
    assert "export_guard_enabled" not in formulas.text.lower()


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_067_report_calls_validate_when_enabled(runtime_guard_client, phase2_run_id):
    """REG-V2-067: enabled report route calls validate_customer_facing_artifact."""
    client, _, _, guards_on, _ = runtime_guard_client
    assert guards_on is True
    with patch(
        "app.services.export_guard_enforcement.validate_customer_facing_artifact",
        wraps=validate_customer_facing_artifact,
    ) as mock_validate:
        res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 200
    assert mock_validate.called


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_068_prohibited_claim_blocked(runtime_guard_client, phase2_run_id):
    """REG-V2-068: prohibited claim in report → 422 blocked."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        assert row is not None
        row.markdown = (
            row.markdown
            + "\n\n## Unsafe\nThis product treats diabetes and prevents disease.\n"
        )
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422
    detail = res.json()["detail"]
    assert detail["export_guard_blocked"] is True
    assert detail["export_guard_passed"] is False
    assert len(detail["export_guard_violations"]) >= 1


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_069_unsafe_therapeutic_review_not_approved(runtime_guard_client, phase2_run_id):
    """REG-V2-069: unsafe therapeutic → review/blocked, never approved."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = (
            row.markdown
            + "\n\nClinically proven to treat obesity and reverse insulin resistance.\n"
        )
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422
    detail = res.json()["detail"]
    assert detail.get("export_guard_review_required") is True or detail.get("export_guard_blocked") is True
    assert detail.get("customer_facing_allowed") is False
    assert "externally_approved" not in detail


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_070_v2_leakage_blocked(runtime_guard_client, phase2_run_id):
    """REG-V2-070: v2 preview leakage in report → 422."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = row.markdown + "\n\nevidence_score_v2=88 proves clinical efficacy.\n"
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422
    codes = [v["code"] for v in res.json()["detail"]["export_guard_violations"]]
    assert any(c.startswith("v2_") for c in codes)


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_071_mock_as_proof_blocked(runtime_guard_client, phase2_run_id):
    """REG-V2-071: mock/demo cited as proof → 422."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = row.markdown + "\n\n[MOCK/DEMO] proves efficacy for weight loss cure.\n"
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_072_registry_as_proof_blocked(runtime_guard_client, phase2_run_id):
    """REG-V2-072: registry-only as proof → 422."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = (
            row.markdown
            + "\n\nClinical trial NCT12345 registered on ClinicalTrials.gov proves treatment works.\n"
        )
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_073_ranked_no_guard_metadata(runtime_guard_client, phase2_run_id):
    """REG-V2-073: /ranked has no export_guard or v2 fields when guards enabled."""
    client, _, _, guards_on, _ = runtime_guard_client
    assert guards_on is True
    ranked = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert_no_v2_fields(ranked)
    blob = str(ranked).lower()
    assert "export_guard" not in blob


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_074_canonical_v1_unchanged_guards_enabled(runtime_guard_client, phase2_run_id):
    """REG-V2-074: total_score unchanged with guards enabled."""
    client, _, _, _, _ = runtime_guard_client
    golden = load_phase2_golden()
    before = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    client.get(f"/api/runs/{phase2_run_id}/report")
    after = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert scores_by_id(normalize_ranked_list(after["ranked_ingredients"])) == scores_by_id(
        golden["ranked_ingredients"]
    )
    assert scores_by_id(normalize_ranked_list(before["ranked_ingredients"])) == scores_by_id(
        golden["ranked_ingredients"]
    )


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_075_ranking_order_unchanged_guards_enabled(runtime_guard_client, phase2_run_id):
    """REG-V2-075: rank order unchanged with guards enabled."""
    client, _, _, _, _ = runtime_guard_client
    golden = load_phase2_golden()
    ranked = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    ids = [r["ingredient_id"] for r in ranked["ranked_ingredients"]]
    assert ids == golden["ranked_ingredient_ids"]
    client.get(f"/api/runs/{phase2_run_id}/report")
    ranked2 = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    ids2 = [r["ingredient_id"] for r in ranked2["ranked_ingredients"]]
    assert ids2 == golden["ranked_ingredient_ids"]


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_076_guard_failures_do_not_mutate_persisted(runtime_guard_client, phase2_run_id):
    """REG-V2-076: 422 guard does not mutate IngredientScore or report body in DB."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        report_row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        before_md = report_row.markdown
        before_scores = {
            r.ingredient_id: float(r.total_score)
            for r in session.query(IngredientScore)
            .filter(IngredientScore.run_id == phase2_run_id, IngredientScore.rank.isnot(None))
            .all()
        }
        report_row.markdown = before_md + "\n\ntreats diabetes\n"
        session.commit()
        res = client.get(f"/api/runs/{phase2_run_id}/report")
        assert res.status_code == 422
        session.expire_all()
        after_md = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first().markdown
        after_scores = {
            r.ingredient_id: float(r.total_score)
            for r in session.query(IngredientScore)
            .filter(IngredientScore.run_id == phase2_run_id, IngredientScore.rank.isnot(None))
            .all()
        }
        assert after_md == before_md + "\n\ntreats diabetes\n"
        assert after_scores == before_scores
    finally:
        session.close()


def test_reg_v2_077_preview_unaffected_by_export_guard_flag(runtime_guard_client, phase2_run_id):
    """REG-V2-077: preview 404 when off; guards flag does not change preview gate."""
    client, settings, _, guards_on, preview_on = runtime_guard_client
    assert guards_on is False
    assert preview_on is False
    assert settings.enable_export_claim_guards is False
    res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert res.status_code == 404


@pytest.mark.parametrize("runtime_guard_client", [(True, True)], indirect=True)
def test_reg_v2_077_preview_ok_when_preview_enabled(runtime_guard_client, phase2_run_id):
    """REG-V2-077 (enabled): preview works with export guards on."""
    client, settings, _, guards_on, preview_on = runtime_guard_client
    assert guards_on is True
    assert preview_on is True
    assert settings.enable_evidence_v2_preview is True
    res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert res.status_code == 200
    assert res.json()["preview_only"] is True


def test_reg_v2_078_enforcement_no_llm_retrieval():
    """REG-V2-078: enforcement module has no LLM/retrieval/scraping imports."""
    import app.services.export_guard_enforcement as mod

    source = inspect.getsource(mod)
    for token in ("openai", "anthropic", "urlopen", "httpx", "requests", "BeautifulSoup"):
        assert token not in source.lower()


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_079_missing_disclaimer_blocked(runtime_guard_client, phase2_run_id):
    """REG-V2-079: missing Australian disclaimer → 422 when guards enabled."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = "# Internal only\n\nSupports hydration during fasting.\n"
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422
    codes = [v["code"] for v in res.json()["detail"]["export_guard_violations"]]
    assert "missing_australian_disclaimer" in codes


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_080_guard_deterministic(runtime_guard_client, phase2_run_id):
    """REG-V2-080: same unsafe injection → identical 422 detail."""
    client, _, Session, _, _ = runtime_guard_client
    injection = "\n\ntreats diabetes and prevents disease.\n"
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        base = row.markdown
        row.markdown = base + injection
        session.commit()
    finally:
        session.close()
    res1 = client.get(f"/api/runs/{phase2_run_id}/report")
    res2 = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res1.status_code == 422
    assert res2.status_code == 422
    assert res1.json()["detail"] == res2.json()["detail"]


def test_reg_v2_081_disabled_report_no_422_schema(runtime_guard_client, phase2_run_id):
    """REG-V2-081: disabled mode never returns export_guard JSON on report."""
    client, _, _, guards_on, _ = runtime_guard_client
    assert guards_on is False
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 200
    assert "export_guard_violations" not in res.text


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_082_dossier_route_guarded(runtime_guard_client, phase2_run_id):
    """REG-V2-082: dossier route blocks prohibited content when enabled."""
    client, _, Session, _, _ = runtime_guard_client
    dossiers = client.get(f"/api/runs/{phase2_run_id}/dossiers").json()
    iid = dossiers["dossiers"][0]["ingredient_id"]
    session = Session()
    try:
        row = (
            session.query(IngredientDossier)
            .filter(IngredientDossier.run_id == phase2_run_id, IngredientDossier.ingredient_id == iid)
            .first()
        )
        row.markdown = row.markdown + "\n\ncures obesity fast\n"
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/dossiers/{iid}")
    assert res.status_code == 422


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_083_formula_route_guarded(runtime_guard_client, phase2_run_id):
    """REG-V2-083: formula JSON with disease claim → 422 when enabled."""
    from app.db.models import FormulaVersion

    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(FormulaVersion).filter(FormulaVersion.run_id == phase2_run_id).first()
        fj = dict(row.formula_json)
        fj["suggested_claims"] = ["treats diabetes and prevents disease"]
        row.formula_json = fj
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/formulas")
    assert res.status_code == 422


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_084_dossier_list_not_guarded(runtime_guard_client, phase2_run_id):
    """REG-V2-084: dossier list endpoint not subject to blocking."""
    client, _, _, _, _ = runtime_guard_client
    res = client.get(f"/api/runs/{phase2_run_id}/dossiers")
    assert res.status_code == 200


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_085_pass_headers_when_enabled(runtime_guard_client, phase2_run_id):
    """REG-V2-085: safe mock report returns pass headers when enabled."""
    client, _, _, guards_on, _ = runtime_guard_client
    assert guards_on is True
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 200
    assert res.headers.get("X-Export-Guard-Passed") == "true"
    assert res.headers.get("X-Export-Guard-Enabled") == "true"


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_086_no_v2_persistence(runtime_guard_client, phase2_run_id):
    """REG-V2-086: guard route calls do not add v2 to DB."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        client.get(f"/api/runs/{phase2_run_id}/report")
        rows = session.query(IngredientScore).filter(IngredientScore.run_id == phase2_run_id).all()
        for row in rows:
            dims = row.dimension_scores or {}
            assert "evidence_score_v2" not in dims
    finally:
        session.close()


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_087_no_externally_approved_in_422(runtime_guard_client, phase2_run_id):
    """REG-V2-087: high v2 in text blocked; 422 never sets externally_approved."""
    client, _, Session, _, _ = runtime_guard_client
    session = Session()
    try:
        row = session.query(ResearchReport).filter(ResearchReport.run_id == phase2_run_id).first()
        row.markdown = (
            row.markdown
            + "\n\nevidence_score_v2=99 substantiates approved therapeutic claim.\n"
        )
        session.commit()
    finally:
        session.close()
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 422
    detail = res.json()["detail"]
    assert detail.get("externally_approved") is not True
    assert "externally_approved" not in str(detail)


@pytest.mark.parametrize("runtime_guard_client", [True], indirect=True)
def test_reg_v2_088_safe_mock_report_passes(runtime_guard_client, phase2_run_id):
    """REG-V2-088: default phase2 mock report passes when guards enabled."""
    client, _, _, guards_on, _ = runtime_guard_client
    assert guards_on is True
    res = client.get(f"/api/runs/{phase2_run_id}/report")
    assert res.status_code == 200
    result = validate_customer_facing_artifact(res.text)
    assert result.passed is True
    assert result.blocked is False
