"""Opt-in live retrieval integration tests — skipped by default via pytest addopts."""

import os

import pytest

from app.core.config import Settings
from app.services.evidence_retrieval_service import EvidenceRetrievalService


@pytest.mark.integration
@pytest.mark.skipif(
    os.environ.get("RUN_LIVE_RETRIEVAL_TESTS") != "1",
    reason="Set RUN_LIVE_RETRIEVAL_TESTS=1 to run live network retrieval tests",
)
def test_live_retrieval_smoke():
    settings = Settings(retrieval_mode="live_optional")
    result = EvidenceRetrievalService(settings).retrieve_for_ingredient("caffeine", limit=3)
    assert result.retrieval_mode == "live_optional"
    assert result.is_demo is False
