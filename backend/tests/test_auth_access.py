"""AUTH-REG — Phase 17 internal token access control."""

from __future__ import annotations

import importlib
import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.golden_canonical_v1 import assert_no_v2_fields, normalize_ranked_list, scores_by_id

pytestmark = pytest.mark.auth_reg

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

TEST_TOKENS_JSON = json.dumps(
    {
        "admin-token": "developer_admin",
        "researcher-token": "internal_researcher",
        "compliance-token": "compliance_reviewer",
        "readonly-token": "read_only_viewer",
    }
)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _patch_get_settings(monkeypatch, settings: Settings, *, clear_cache: bool = False) -> None:
    import app.api.routes.evidence as evidence_mod
    import app.api.routes.evidence_v2_preview as preview_mod
    import app.api.routes.phase2 as phase2_mod
    import app.api.routes.runs as runs_mod
    import app.auth.dependencies as auth_deps_mod
    import app.core.config as config_mod
    import app.orchestrator.runner as runner_mod
    import app.services.export_guard_enforcement as enforcement_mod

    if clear_cache and hasattr(config_mod.get_settings, "cache_clear"):
        config_mod.get_settings.cache_clear()

    def _settings() -> Settings:
        return settings

    for mod in (
        config_mod,
        runner_mod,
        runs_mod,
        phase2_mod,
        preview_mod,
        evidence_mod,
        enforcement_mod,
        auth_deps_mod,
    ):
        monkeypatch.setattr(mod, "get_settings", _settings)


@pytest.fixture
def auth_client(tmp_path, monkeypatch, request):
    """TestClient with auth settings; request.param = dict of Settings overrides."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    overrides = dict(getattr(request, "param", {}) or {})
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    monkeypatch.delenv("AUTH_MODE", raising=False)
    monkeypatch.delenv("INTERNAL_API_TOKENS_JSON", raising=False)
    monkeypatch.delenv("INTERNAL_API_TOKEN", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    db_path = tmp_path / "auth_reg.db"
    database_url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        enable_pilot_upload=False,
        enable_evidence_v2_preview=overrides.pop("enable_evidence_v2_preview", False),
        enable_export_claim_guards=overrides.pop("enable_export_claim_guards", False),
        environment=overrides.pop("environment", "local"),
        require_auth=overrides.pop("require_auth", False),
        auth_mode=overrides.pop("auth_mode", "disabled"),
        internal_api_tokens_json=overrides.pop("internal_api_tokens_json", None),
        internal_api_token=overrides.pop("internal_api_token", None),
        auth_bypass_local_only=overrides.pop("auth_bypass_local_only", True),
        **overrides,
    )
    if settings.require_auth and settings.auth_mode == "internal_token":
        if not settings.internal_api_tokens_json and not settings.internal_api_token:
            settings = Settings(
                **{
                    **settings.model_dump(),
                    "internal_api_tokens_json": TEST_TOKENS_JSON,
                }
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
        yield client, settings


def _create_phase2_run(client: TestClient, headers: dict | None = None) -> str:
    res = client.post("/api/runs/phase2", headers=headers or {})
    assert res.status_code == 200, res.text
    return res.json()["run_id"]


def test_auth_001_disabled_preserves_behaviour(auth_client):
    """AUTH-001: auth off — unauthenticated requests work."""
    client, settings = auth_client
    assert settings.require_auth is False
    run_id = _create_phase2_run(client)
    ranked = client.get(f"/api/runs/{run_id}/ranked")
    assert ranked.status_code == 200
    assert "ranked_ingredients" in ranked.json()


@pytest.fixture
def auth_required_client(tmp_path, monkeypatch):
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    monkeypatch.delenv("AUTH_MODE", raising=False)
    monkeypatch.delenv("INTERNAL_API_TOKENS_JSON", raising=False)
    monkeypatch.delenv("INTERNAL_API_TOKEN", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    db_path = tmp_path / "auth_required.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        require_auth=True,
        auth_mode="internal_token",
        internal_api_tokens_json=TEST_TOKENS_JSON,
        environment="local",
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
        yield client, settings


def test_auth_002_blocks_unauthenticated(auth_required_client):
    client, _ = auth_required_client
    assert client.get("/api/runs/test-run/ranked").status_code == 401
    body = client.get("/api/runs/test-run/ranked").json()
    assert body["detail"]["code"] == "auth_required"
    assert client.get("/api/runs/test-run/ranked", headers=_auth_header("bad")).status_code == 401


def test_auth_003_researcher_can_view_artefacts(auth_required_client):
    client, _ = auth_required_client
    h = _auth_header("researcher-token")
    run_id = _create_phase2_run(client, h)
    for path in ("ranked", "formulas", "dossiers", "report"):
        res = client.get(f"/api/runs/{run_id}/{path}", headers=h)
        assert res.status_code == 200, path


def test_auth_004_readonly_cannot_start_runs(auth_required_client):
    client, _ = auth_required_client
    h = _auth_header("readonly-token")
    assert client.post("/api/runs", headers=h).status_code == 403
    assert client.post("/api/runs/phase2", headers=h).status_code == 403
    detail = client.post("/api/runs/phase2", headers=h).json()["detail"]
    assert detail["code"] == "forbidden"


def test_auth_005_compliance_can_access_guarded_artefacts(tmp_path, monkeypatch):
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    db_path = tmp_path / "auth_guards.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        enable_export_claim_guards=True,
        require_auth=True,
        auth_mode="internal_token",
        internal_api_tokens_json=TEST_TOKENS_JSON,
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
        h = _auth_header("compliance-token")
        run_id = _create_phase2_run(client, _auth_header("researcher-token"))
        report = client.get(f"/api/runs/{run_id}/report", headers=h)
        assert report.status_code == 200


def test_auth_006_preview_requires_role_and_flag(tmp_path, monkeypatch, auth_required_client):
    client, _ = auth_required_client
    run_id = _create_phase2_run(client, _auth_header("researcher-token"))
    off = client.get(f"/api/runs/{run_id}/evidence-v2-preview", headers=_auth_header("researcher-token"))
    assert off.status_code == 404
    assert client.get(
        f"/api/runs/{run_id}/evidence-v2-preview",
        headers=_auth_header("readonly-token"),
    ).status_code in (403, 404)


def test_auth_006_preview_with_flag_on(tmp_path, monkeypatch):
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    db_path = tmp_path / "auth_preview.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        enable_evidence_v2_preview=True,
        require_auth=True,
        auth_mode="internal_token",
        internal_api_tokens_json=TEST_TOKENS_JSON,
    )
    _patch_get_settings(monkeypatch, settings, clear_cache=True)
    _alembic_upgrade(database_url)
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session_mod, "SessionLocal", Session)
    monkeypatch.setattr(db_session_mod, "engine", engine)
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
        run_id = _create_phase2_run(client, _auth_header("researcher-token"))
        assert client.get(f"/api/runs/{run_id}/evidence-v2-preview").status_code == 401
        assert (
            client.get(
                f"/api/runs/{run_id}/evidence-v2-preview",
                headers=_auth_header("readonly-token"),
            ).status_code
            == 403
        )
        ok = client.get(
            f"/api/runs/{run_id}/evidence-v2-preview",
            headers=_auth_header("researcher-token"),
        )
        assert ok.status_code == 200
        assert "ingredients" in ok.json()


def test_auth_007_guards_with_auth_researcher(tmp_path, monkeypatch):
    """AUTH-007: export guards + auth — researcher can reach routes (200 or 422 per artefact)."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    db_path = tmp_path / "auth_g7.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    settings = Settings(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        enable_export_claim_guards=True,
        require_auth=True,
        auth_mode="internal_token",
        internal_api_tokens_json=TEST_TOKENS_JSON,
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
        h = _auth_header("researcher-token")
        run_id = _create_phase2_run(client, h)
        res = client.get(f"/api/runs/{run_id}/report", headers=h)
        assert res.status_code in (200, 422)


def test_auth_008_009_scores_and_ranking_unchanged(tmp_path, monkeypatch):
    """AUTH-008/009: auth does not change total_score or rank order for same pipeline."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    monkeypatch.delenv("AUTH_MODE", raising=False)
    monkeypatch.delenv("INTERNAL_API_TOKENS_JSON", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)

    db_path = tmp_path / "auth_scores.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    base_kwargs = dict(
        database_url=database_url,
        project_root=WORKSPACE_ROOT,
        agent_mode="mock",
        retrieval_mode="mock",
    )

    def _run_with(settings: Settings) -> dict:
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
            headers = (
                _auth_header("researcher-token")
                if settings.require_auth
                else None
            )
            run_id = _create_phase2_run(client, headers)
            res = client.get(
                f"/api/runs/{run_id}/ranked",
                headers=headers or {},
            )
            assert res.status_code == 200
            return res.json()

    off_settings = Settings(**base_kwargs, require_auth=False, auth_mode="disabled")
    on_settings = Settings(
        **base_kwargs,
        require_auth=True,
        auth_mode="internal_token",
        internal_api_tokens_json=TEST_TOKENS_JSON,
    )
    ranked_off = _run_with(off_settings)
    ranked_on = _run_with(on_settings)

    off_list = normalize_ranked_list(ranked_off["ranked_ingredients"])
    on_list = normalize_ranked_list(ranked_on["ranked_ingredients"])
    assert len(off_list) == len(on_list)
    assert scores_by_id(off_list) == scores_by_id(on_list)
    off_ranks = [x["rank"] for x in off_list]
    on_ranks = [x["rank"] for x in on_list]
    assert off_ranks == on_ranks


def test_auth_010_ranked_shape_for_authorized(auth_required_client):
    client, _ = auth_required_client
    h = _auth_header("readonly-token")
    run_id = _create_phase2_run(client, _auth_header("researcher-token"))
    body = client.get(f"/api/runs/{run_id}/ranked", headers=h).json()
    assert "ranked_ingredients" in body
    assert "scoring_rubric_version" in body
    assert "evidence_score_v2" not in json.dumps(body)


def test_auth_011_tokens_not_logged(auth_required_client, caplog):
    client, _ = auth_required_client
    secret = "researcher-token"
    with caplog.at_level(logging.INFO, logger="audit.auth"):
        client.get("/api/runs/x/ranked", headers=_auth_header(secret))
    assert secret not in caplog.text


def test_auth_012_production_requires_auth():
    settings = Settings(environment="production", require_auth=False, auth_mode="disabled")
    with pytest.raises(ValueError, match="REQUIRE_AUTH"):
        settings.validate_runtime()


def test_auth_013_production_bypass_fails_closed():
    """Production with auth off must fail startup (bypass cannot apply)."""
    settings = Settings(
        environment="production",
        require_auth=False,
        auth_bypass_local_only=True,
        auth_mode="disabled",
    )
    with pytest.raises(ValueError):
        settings.validate_runtime()


def test_auth_015_consistent_error_shapes(auth_required_client):
    client, _ = auth_required_client
    unauth = client.get("/api/runs/x/ranked").json()
    assert unauth["detail"]["code"] == "auth_required"
    forbidden = client.post("/api/runs/phase2", headers=_auth_header("readonly-token")).json()
    assert forbidden["detail"]["code"] == "forbidden"
    assert "required_roles" in forbidden["detail"]


def test_auth_health_unauthenticated(auth_required_client):
    client, _ = auth_required_client
    assert client.get("/api/health").status_code == 200


def test_auth_defaults_require_auth_false():
    settings = Settings(project_root=WORKSPACE_ROOT)
    assert settings.require_auth is False
    assert settings.auth_mode == "disabled"
    assert settings.enable_evidence_v2_preview is False
    assert settings.enable_export_claim_guards is False
