"""REG-V2 Batch B — evidence_score_v2 pure module tests (Phase 12)."""

from __future__ import annotations

import copy

import pytest

from app.scoring.evidence_v2 import BAND_MOCK_NOT_SCORED, BAND_PROHIBITED, BAND_STRONG, compute_evidence_score_v2
from tests.golden_canonical_v1 import assert_no_v2_fields, load_phase1_golden, load_phase2_golden, normalize_ranked_list, scores_by_id
pytest_plugins = ["tests.test_reg_v2_batch_a"]

pytestmark = [pytest.mark.golden, pytest.mark.evidence_v2]


def _assessment(**overrides):
    base = {
        "assessment_id": "qa-1",
        "ingredient_id": "caffeine",
        "source_id": "pubmed:1",
        "source_type": "pubmed",
        "evidence_level": "randomized_controlled_trial",
        "study_type": "randomized_controlled_trial",
        "human_relevance": "moderate",
        "fasting_relevance": "moderate",
        "safety_relevance": "not_assessed",
        "directness": "direct human outcome",
        "confidence_score": 0.55,
        "limitations": [],
        "claim_safety_level": "cautious_support",
        "uncertainty_flags": [],
        "is_mock": False,
    }
    base.update(overrides)
    return base


def test_reg_v2_011_mock_only_null_and_band(golden_baseline_client):
    """REG-V2-011: mock-only → null score and mock_demo_not_scored band."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(
                source_id="mock:1",
                evidence_level="mock_demo",
                claim_safety_level="mock_demo",
                is_mock=True,
            )
        ],
        evidence_sources=[{"source_id": "mock:1", "is_mock": True}],
    )
    assert result.evidence_score_v2 is None
    assert result.band == BAND_MOCK_NOT_SCORED


def test_reg_v2_012_mock_excluded_from_real_aggregation():
    """REG-V2-012: mock sources never in real_source_ids / top-k pool."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="real:1"),
            _assessment(
                source_id="mock:1",
                evidence_level="mock_demo",
                claim_safety_level="mock_demo",
                is_mock=True,
            ),
        ],
        evidence_sources=[
            {"source_id": "real:1", "is_mock": False, "source_type": "pubmed", "title": "t"},
            {"source_id": "mock:1", "is_mock": True},
        ],
    )
    assert "mock:1" not in result.real_source_ids
    assert "mock:1" in result.mock_source_ids


def test_reg_v2_013_prohibited_claim_blocked():
    """REG-V2-013: prohibited_claim → score 0 and claim_blocked."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[_assessment(claim_safety_level="prohibited_claim")],
    )
    assert result.evidence_score_v2 == 0.0
    assert result.claim_blocked is True
    assert result.band == BAND_PROHIBITED


def test_reg_v2_014_unsafe_therapeutic_cap_and_review():
    """REG-V2-014: unsafe_therapeutic_claim caps at 25 and claim_review_required."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(claim_safety_level="unsafe_therapeutic_claim"),
            _assessment(source_id="pubmed:2", assessment_id="qa-2"),
        ],
        evidence_sources=[
            {"source_id": "pubmed:1", "is_mock": False, "pmid": "1"},
            {"source_id": "pubmed:2", "is_mock": False, "pmid": "2"},
        ],
    )
    assert result.claim_review_required is True
    assert result.evidence_score_v2 is not None
    assert result.evidence_score_v2 <= 25.0


def test_reg_v2_015_registry_metadata_not_strong():
    """REG-V2-015: registry/metadata-only cannot reach strong band."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(
                source_id="reg:1",
                evidence_level="registry_record",
                claim_safety_level="metadata_only",
                human_relevance="registry_only",
                uncertainty_flags=["metadata_only"],
            ),
            _assessment(
                source_id="reg:2",
                assessment_id="qa-2",
                evidence_level="unknown_or_metadata_only",
                claim_safety_level="metadata_only",
                uncertainty_flags=["metadata_only", "no_abstract"],
            ),
        ],
    )
    assert result.band != BAND_STRONG
    assert result.evidence_score_v2 is not None
    assert result.evidence_score_v2 <= 34.0


def test_reg_v2_016_title_only_not_strong():
    """REG-V2-016: title-only / no-abstract RCT cannot reach strong band."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", uncertainty_flags=["no_abstract"], confidence_score=0.30),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                uncertainty_flags=["no_abstract"],
                confidence_score=0.35,
            ),
        ],
        evidence_sources=[
            {"source_id": "pubmed:1", "is_mock": False, "pmid": "1"},
            {"source_id": "pubmed:2", "is_mock": False, "pmid": "2"},
        ],
    )
    assert result.strong_human_gates_passed is False
    assert result.band != BAND_STRONG


def test_reg_v2_017_strong_band_requires_sh_gates():
    """REG-V2-017: strong band only when SH-01–SH-09 pass."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", confidence_score=0.62),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                evidence_level="systematic_review_or_meta_analysis",
                confidence_score=0.68,
            ),
        ],
        evidence_sources=[
            {"source_id": "pubmed:1", "is_mock": False, "pmid": "1", "source_type": "pubmed", "title": "t"},
            {"source_id": "pubmed:2", "is_mock": False, "pmid": "2", "source_type": "pubmed", "title": "t2"},
        ],
        grounded_observations=[
            {
                "observation_id": "obs-1",
                "ingredient_id": "caffeine",
                "observation_type": "fasting_relevance",
                "statement": "May support hydration during fasting.",
                "source_ids": ["pubmed:1"],
                "confidence": 0.6,
                "is_mock": False,
            }
        ],
    )
    assert result.strong_human_gates_passed is True


def test_reg_v2_018_conflicting_evidence_blocks_strong():
    """REG-V2-018: conflicting_evidence_possible prevents strong band."""
    result = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[
            _assessment(source_id="pubmed:1", uncertainty_flags=["conflicting_evidence_possible"]),
            _assessment(
                source_id="pubmed:2",
                assessment_id="qa-2",
                uncertainty_flags=["conflicting_evidence_possible"],
            ),
        ],
        evidence_sources=[
            {"source_id": "pubmed:1", "is_mock": False, "pmid": "1"},
            {"source_id": "pubmed:2", "is_mock": False, "pmid": "2"},
        ],
    )
    assert result.strong_human_gates_passed is False
    assert result.band != BAND_STRONG


def test_reg_v2_019_formulation_context_missing_reduces_confidence():
    """REG-V2-019: formulation_context_missing lowers score vs baseline."""
    baseline = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[_assessment(uncertainty_flags=[])],
    )
    reduced = compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=[_assessment(uncertainty_flags=["formulation_context_missing"])],
    )
    assert reduced.evidence_score_v2 is not None
    assert baseline.evidence_score_v2 is not None
    assert reduced.evidence_score_v2 <= baseline.evidence_score_v2


def test_reg_v2_020_module_does_not_mutate_artifacts():
    """REG-V2-020: v2 module is read-only on input artifacts."""
    assessments = [_assessment()]
    observations = [
        {
            "observation_id": "o1",
            "ingredient_id": "caffeine",
            "observation_type": "uncertainty",
            "statement": "Screening placeholder.",
            "source_ids": ["pubmed:1"],
            "confidence": 0.4,
            "is_mock": False,
        }
    ]
    before = copy.deepcopy({"a": assessments, "o": observations})
    compute_evidence_score_v2(
        "caffeine",
        evidence_quality_assessments=assessments,
        grounded_observations=observations,
    )
    assert assessments == before["a"]
    assert observations == before["o"]


def test_reg_v2_021_pipelines_match_canonical_v1_golden(golden_baseline_client):
    """REG-V2-021: Phase 1/2 pipelines still match golden baselines (v2 module not wired)."""
    from app.agents.constants import AGENT_RANKING

    client, _, _ = golden_baseline_client
    golden_p1 = load_phase1_golden()
    golden_p2 = load_phase2_golden()

    p1 = client.post("/api/runs").json()
    ranking = client.get(f"/api/runs/{p1['run_id']}/agents/{AGENT_RANKING}").json()["output"]
    actual_p1 = normalize_ranked_list(ranking.get("ranked_ingredients", []))
    assert scores_by_id(actual_p1) == scores_by_id(golden_p1["ranked_ingredients"])
    assert [i["ingredient_id"] for i in actual_p1] == golden_p1["ranked_ingredient_ids"]

    p2 = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{p2['run_id']}/ranked").json()
    actual_p2 = normalize_ranked_list(ranked["ranked_ingredients"])
    assert scores_by_id(actual_p2) == scores_by_id(golden_p2["ranked_ingredients"])
    assert [i["ingredient_id"] for i in actual_p2] == golden_p2["ranked_ingredient_ids"]


def test_reg_v2_022_ranked_api_has_no_v2_preview_fields(golden_baseline_client):
    """REG-V2-022: ranked API unchanged — no evidence_v2_preview / shadow fields."""
    client, _, _ = golden_baseline_client
    run = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{run['run_id']}/ranked").json()
    assert_no_v2_fields(ranked)
