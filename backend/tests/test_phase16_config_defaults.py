"""Phase 16: operational safety defaults (config only)."""

from __future__ import annotations

from pathlib import Path

from app.core.config import Settings


def test_phase16_defaults_are_safe():
    settings = Settings(project_root=Path("."))
    assert settings.agent_mode == "mock"
    assert settings.retrieval_mode == "mock"
    assert settings.enable_pilot_upload is False
    assert settings.enable_evidence_v2_preview is False
    assert settings.enable_export_claim_guards is False
    assert settings.require_auth is False
    assert settings.auth_mode == "disabled"

