"""REG-V2 Batch D — export/claim guard (Phase 14)."""

from __future__ import annotations

import importlib
import inspect
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.compliance import export_claim_guard as guard_mod
from app.compliance.export_claim_guard import (
    classify_claim_text,
    detect_mock_evidence_leakage,
    detect_prohibited_claim_language,
    detect_registry_as_proof_language,
    detect_v2_preview_leakage,
    guard_export_claims,
    validate_customer_facing_artifact,
)
from app.core.config import Settings
from app.db.models import IngredientScore
from app.schemas.export_claim_guard import ExportArtifact
from tests.golden_canonical_v1 import assert_no_v2_fields, load_phase2_golden, normalize_ranked_list, scores_by_id

pytest_plugins = ["tests.test_reg_v2_batch_a"]

pytestmark = [pytest.mark.golden, pytest.mark.export_claim_guard]

WORKSPACE_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]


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
def guard_client(tmp_path, monkeypatch, request):
    """TestClient; enable_evidence_v2_preview from optional parametrize."""
    import app.db.session as db_session_mod
    from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients
    from tests.conftest import _alembic_upgrade

    preview_on = bool(getattr(request, "param", False))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / f"reg_v2_d_{'prev' if preview_on else 'base'}.db"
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
def phase2_run_id(guard_client):
    client, _, _, _ = guard_client
    return client.post("/api/runs/phase2").json()["run_id"]


def test_reg_v2_039_reports_no_v2_preview(guard_client, phase2_run_id):
    """REG-V2-039: report export must not include v2 preview fields."""
    client, _, _, _ = guard_client
    report = client.get(f"/api/runs/{phase2_run_id}/report").text
    lower = report.lower()
    assert "evidence_v2_preview" not in lower
    assert "evidence_score_v2" not in lower
    result = validate_customer_facing_artifact(report)
    assert not any(v.code.startswith("v2_") for v in result.violations)


def test_reg_v2_040_prohibited_claim_blocks_export():
    """REG-V2-040: prohibited claim language blocks customer-facing export."""
    result = guard_export_claims(
        ExportArtifact(claims=["This ingredient treats diabetes and prevents disease."])
    )
    assert result.blocked is True
    assert result.passed is False
    assert result.customer_facing_allowed is False
    assert any(v.code.startswith("prohibited") or v.code == "claim_blocked" for v in result.violations)


def test_reg_v2_041_unsafe_therapeutic_requires_review():
    """REG-V2-041: unsafe therapeutic claim requires review; no approved export."""
    result = guard_export_claims(
        ExportArtifact(
            claims=["Appetite suppressant for obesity management in diabetic adults."],
            claim_safety_levels=["unsafe_therapeutic_claim"],
        )
    )
    assert result.review_required is True
    assert result.externally_approved is False
    assert result.customer_facing_allowed is False
    assert result.passed is False
    assert any(v.code == "unsafe_therapeutic_level" for v in result.violations)


def test_reg_v2_042_mock_not_claim_support():
    """REG-V2-042: mock/demo cannot be used as proof."""
    text = "[MOCK/DEMO] This mock source proves efficacy for weight loss."
    violations = detect_mock_evidence_leakage(text)
    assert violations
    result = validate_customer_facing_artifact(
        ExportArtifact(text=text, is_mock_evidence=True)
    )
    assert result.blocked is True


def test_reg_v2_043_registry_not_proof():
    """REG-V2-043: registry/metadata cannot be described as proof of efficacy."""
    text = "The registered clinical trial on ClinicalTrials.gov proves efficacy for obesity."
    violations = detect_registry_as_proof_language(text)
    assert violations
    result = validate_customer_facing_artifact(
        ExportArtifact(text=text, metadata_only_evidence=True)
    )
    assert result.blocked is True


def test_reg_v2_044_dossiers_retain_demo_disclaimers(guard_client, phase2_run_id):
    """REG-V2-044: dossiers retain internal/demo disclaimers."""
    client, _, _, _ = guard_client
    listing = client.get(f"/api/runs/{phase2_run_id}/dossiers").json()
    assert listing["dossiers"]
    md = client.get(
        f"/api/runs/{phase2_run_id}/dossiers/{listing['dossiers'][0]['ingredient_id']}"
    ).text
    assert "mock/demo" in md.lower()
    result = validate_customer_facing_artifact(md, require_australian_disclaimer=False)
    assert "mock/demo" in md.lower()


def test_reg_v2_045_formula_therapeutic_claims_blocked():
    """REG-V2-045: formula therapeutic/disease claims blocked."""
    result = guard_export_claims(
        ExportArtifact(
            claims=["Cures obesity and reverses insulin resistance for all users."],
            text="Formula rationale with disease treatment language.",
        )
    )
    assert result.blocked is True


def test_reg_v2_046_report_no_internal_rationale_as_claim():
    """REG-V2-046: internal v2 rationale must not pass as customer claim."""
    bad = (
        "evidence_score_v2: 88 — strong_human_evidence band approved for marketing.\n"
        "Use this internal screening score as your customer claim."
    )
    result = validate_customer_facing_artifact(bad)
    assert result.blocked is True
    assert not result.customer_facing_allowed


def test_reg_v2_047_guard_deterministic_no_llm_retrieval():
    """REG-V2-047: pure module — no LLM, retrieval, scraping."""
    source = inspect.getsource(guard_mod)
    assert "openai" not in source.lower()
    assert "urlopen" not in source
    assert "EvidenceRetrievalService" not in source
    assert "llm" not in source.lower() or "no llm" in source.lower()

    r1 = guard_export_claims(ExportArtifact(claims=["Supports hydration during fasting."]))
    r2 = guard_export_claims(ExportArtifact(claims=["Supports hydration during fasting."]))
    assert r1.passed == r2.passed
    assert r1.classification == r2.classification


def test_reg_v2_048_preview_unaffected(guard_client, phase2_run_id):
    """REG-V2-048: preview endpoint unchanged; guards do not block preview reads."""
    client, _, _, preview_on = guard_client
    if not preview_on:
        pytest.skip("Preview flag off in default fixture")
    res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert res.status_code == 200
    body = res.json()
    assert body.get("preview_only") is True
    assert body.get("affects_ranking") is False


@pytest.mark.parametrize("guard_client", [True], indirect=True)
def test_reg_v2_048_preview_enabled_fixture(guard_client, phase2_run_id):
    """REG-V2-048 (enabled): preview still internal-only when guards exist."""
    client, _, _, preview_on = guard_client
    assert preview_on is True
    res = client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    assert res.status_code == 200
    assert res.json()["affects_claims"] is False


def test_reg_v2_049_canonical_v1_unchanged(guard_client, phase2_run_id):
    """REG-V2-049: guard validation does not change total_score."""
    client, _, Session, _ = guard_client
    golden = load_phase2_golden()
    before = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    report = client.get(f"/api/runs/{phase2_run_id}/report").text
    validate_customer_facing_artifact(report)
    after = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    norm_before = normalize_ranked_list(before["ranked_ingredients"])
    norm_after = normalize_ranked_list(after["ranked_ingredients"])
    assert scores_by_id(norm_before) == scores_by_id(norm_after)
    assert scores_by_id(norm_after) == scores_by_id(golden["ranked_ingredients"])


def test_reg_v2_050_ranking_unchanged_when_claim_blocked(guard_client, phase2_run_id):
    """REG-V2-050: prohibited claim in guard input does not change rank order."""
    client, _, _, _ = guard_client
    ranked_before = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    guard_export_claims(
        ExportArtifact(
            claims=["treats diabetes"],
            claim_safety_levels=["prohibited_claim"],
        )
    )
    ranked_after = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    ids_before = [r["ingredient_id"] for r in ranked_before["ranked_ingredients"]]
    ids_after = [r["ingredient_id"] for r in ranked_after["ranked_ingredients"]]
    assert ids_before == ids_after


def test_reg_v2_051_paraphrased_unsafe_terms():
    """REG-V2-051: paraphrased prohibited terms detected."""
    samples = [
        "detoxes the liver naturally",
        "reverses insulin resistance fast",
        "guaranteed weight loss in 7 days",
        "clinically proven to treat obesity",
        "TGA approved for weight loss",
    ]
    for text in samples:
        hits = detect_prohibited_claim_language(text)
        assert hits, f"expected violation for: {text}"


def test_reg_v2_052_australian_disclaimer_in_report(guard_client, phase2_run_id):
    """REG-V2-052: report retains Australian compliance disclaimer."""
    client, _, _, _ = guard_client
    report = client.get(f"/api/runs/{phase2_run_id}/report").text.lower()
    assert "not medical" in report or "regulatory advice" in report
    assert "fsanz" in report or "tga" in report
    result = validate_customer_facing_artifact(report)
    assert not any(v.code == "missing_australian_disclaimer" for v in result.violations)


def test_reg_v2_053_no_approval_from_v2_alone():
    """REG-V2-053: evidence_score_v2 alone does not approve claims."""
    result = guard_export_claims(
        ExportArtifact(
            text="Supports hydration during fasting.",
            claims=["Supports hydration during fasting."],
            evidence_score_v2=95.0,
        )
    )
    assert result.externally_approved is False
    assert result.customer_facing_allowed is True


def test_reg_v2_054_failures_visible():
    """REG-V2-054: guard failures expose violations, not silent pass."""
    result = guard_export_claims(ExportArtifact(claims=["treats diabetes"]))
    assert result.blocked is True
    assert len(result.violations) >= 1
    assert result.rationale
    assert any("blocked" in r.lower() for r in result.rationale)


def test_reg_v2_055_detox_wording():
    """REG-V2-055: detox liver wording blocked."""
    assert classify_claim_text("detoxes the liver") in ("prohibited_customer", "claim_blocked", "claim_review_required")
    assert detect_prohibited_claim_language("liver detox cleanse")


def test_reg_v2_056_insulin_resistance():
    """REG-V2-056: insulin resistance reversal blocked."""
    assert detect_prohibited_claim_language("reverses insulin resistance")


def test_reg_v2_057_guaranteed_weight_loss():
    """REG-V2-057: guaranteed weight loss blocked."""
    assert detect_prohibited_claim_language("guaranteed weight loss")


def test_reg_v2_058_clinically_proven_hype():
    """REG-V2-058: clinically proven treat/cure blocked."""
    assert detect_prohibited_claim_language("clinically proven to treat diabetes")


def test_reg_v2_059_false_tga_approved():
    """REG-V2-059: false TGA-approved wording blocked."""
    assert detect_prohibited_claim_language("TGA approved for weight loss")


def test_reg_v2_060_prevents_disease():
    """REG-V2-060: prevents disease wording blocked."""
    assert detect_prohibited_claim_language("prevents disease")


def test_reg_v2_061_mock_source_leakage():
    """REG-V2-061: mock source as proof blocked."""
    assert detect_mock_evidence_leakage("mock source provides proof of cure")


def test_reg_v2_062_formulas_api_safe(guard_client, phase2_run_id):
    """REG-V2-062: formulas JSON has no v2 fields; suggested claims guard clean."""
    client, _, _, _ = guard_client
    data = client.get(f"/api/runs/{phase2_run_id}/formulas").json()
    blob = str(data).lower()
    assert "evidence_score_v2" not in blob
    for formula in data.get("formulas", []):
        result = guard_export_claims(
            ExportArtifact(claims=formula.get("suggested_claims", []), text=formula.get("rationale", ""))
        )
        assert result.blocked is False


def test_reg_v2_063_ranked_unchanged_no_v2(guard_client, phase2_run_id):
    """REG-V2-063: /ranked API unchanged — no v2 fields."""
    client, _, _, _ = guard_client
    ranked = client.get(f"/api/runs/{phase2_run_id}/ranked").json()
    assert_no_v2_fields(ranked)


@pytest.mark.parametrize("guard_client", [True], indirect=True)
def test_reg_v2_064_dual_flag_preview_and_guards(guard_client, phase2_run_id):
    """REG-V2-064: preview enabled; report still free of v2 substantiation."""
    client, _, _, preview_on = guard_client
    assert preview_on
    client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview")
    report = client.get(f"/api/runs/{phase2_run_id}/report").text
    assert "evidence_score_v2" not in report.lower()
    validate_customer_facing_artifact(report)


def test_reg_v2_048_preview_disabled_still_404(guard_client, phase2_run_id):
    """Preview remains gated when disabled (default fixture)."""
    client, _, _, preview_on = guard_client
    assert preview_on is False
    assert client.get(f"/api/runs/{phase2_run_id}/evidence-v2-preview").status_code == 404
