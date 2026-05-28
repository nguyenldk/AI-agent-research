"""
Pure evidence_score_v2 calculation (Phase 12).

Not wired to canonical_v1, ranking, API, or persistence by default.
See docs/design/EVIDENCE_SCORE_V2_IMPLEMENTATION_PLAN.md §1.2.
"""

from __future__ import annotations

from typing import Any, Mapping

from app.agents.evidence_quality import classify_claim_safety_for_text
from app.schemas.evidence_score_v2 import (
    EVIDENCE_SCORING_VERSION,
    EvidenceScoreV2Result,
)

# Production pipeline must not call v2 until explicitly enabled in a future phase.
EVIDENCE_V2_MODULE_ENABLED_DEFAULT = False

TOP_K_WEIGHTS = (1.0, 0.6, 0.35)
MOCK_AUDIT_CAP_0_1 = 0.14

BAND_MOCK_NOT_SCORED = "mock_demo_not_scored"
BAND_PROHIBITED = "unsafe_prohibited_claim"
BAND_STRONG = "strong_human_evidence"
BAND_MODERATE = "moderate_human_evidence"
BAND_WEAK = "weak_indirect_evidence"
BAND_METADATA = "metadata_only_evidence"

BAND_CEILING_0_1 = {
    BAND_STRONG: 1.0,
    BAND_MODERATE: 0.74,
    BAND_WEAK: 0.54,
    BAND_METADATA: 0.34,
    BAND_PROHIBITED: 0.0,
}

EVIDENCE_LEVEL_BASE: dict[str, float] = {
    "systematic_review_or_meta_analysis": 0.95,
    "randomized_controlled_trial": 0.88,
    "human_clinical_study": 0.82,
    "observational_human_study": 0.72,
    "mechanistic_human_evidence": 0.55,
    "animal_or_in_vitro": 0.40,
    "review_or_background": 0.45,
    "registry_record": 0.25,
    "unknown_or_metadata_only": 0.20,
    "mock_demo": 0.10,
}

CLAIM_MULTIPLIER: dict[str, float] = {
    "safe_structure_function": 1.00,
    "cautious_support": 0.90,
    "insufficient_evidence": 0.70,
    "metadata_only": 0.40,
    "mock_demo": 0.15,
    "unsafe_therapeutic_claim": 0.20,
    "prohibited_claim": 0.00,
}

UNCERTAINTY_MULTIPLIERS: dict[str, float] = {
    "no_human_data_detected": 0.65,
    "disease_context_only": 0.50,
    "non_fasting_context": 0.75,
    "no_abstract": 0.80,
    "metadata_only": 0.55,
    "conflicting_evidence_possible": 0.60,
    "dose_not_established": 0.90,
    "safety_signal_possible": 0.85,
    "mock_source": 0.20,
    "formulation_context_missing": 0.95,
}

RCT_LEVELS = frozenset(
    {"randomized_controlled_trial", "systematic_review_or_meta_analysis"},
)
METADATA_LEVELS = frozenset({"registry_record", "unknown_or_metadata_only"})
DISQUALIFYING_CLAIM = frozenset(
    {"prohibited_claim", "unsafe_therapeutic_claim", "metadata_only", "mock_demo"},
)


def is_evidence_v2_module_enabled() -> bool:
    """Explicit opt-in flag; production remains False in Phase 12."""
    return EVIDENCE_V2_MODULE_ENABLED_DEFAULT


def _as_dict(item: Mapping[str, Any] | Any) -> dict[str, Any]:
    if isinstance(item, dict):
        return item
    if hasattr(item, "model_dump"):
        return item.model_dump()
    return dict(item)


def _mock_source_ids_from_summaries(sources: list[dict[str, Any]]) -> set[str]:
    return {s["source_id"] for s in sources if s.get("is_mock")}


def _is_mock_assessment(assessment: dict[str, Any], mock_source_ids: set[str]) -> bool:
    if assessment.get("is_mock"):
        return True
    if assessment.get("evidence_level") == "mock_demo":
        return True
    if assessment.get("claim_safety_level") == "mock_demo":
        return True
    return assessment.get("source_id") in mock_source_ids


def _split_pools(
    assessments: list[dict[str, Any]],
    mock_source_ids: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    a_mock: list[dict[str, Any]] = []
    a_real: list[dict[str, Any]] = []
    for raw in assessments:
        a = _as_dict(raw)
        if _is_mock_assessment(a, mock_source_ids):
            a_mock.append(a)
        else:
            a_real.append(a)
    return a_real, a_mock


def _uncertainty_factor(flags: list[str]) -> float:
    u = 1.0
    for flag in flags:
        u *= UNCERTAINTY_MULTIPLIERS.get(flag, 1.0)
    return max(u, 0.10)


def _confidence_cap(flags: list[str]) -> float:
    cap = 0.60
    if "no_human_data_detected" in flags:
        cap = min(cap, 0.35)
    if "conflicting_evidence_possible" in flags:
        cap = min(cap, 0.55)
    return cap


def _relevance_factor(assessment: dict[str, Any], flags: list[str]) -> float:
    fasting = (assessment.get("fasting_relevance") or "low").lower()
    directness = (assessment.get("directness") or "").lower()
    if fasting in ("high", "moderate") and "registry" not in directness:
        return 1.0 if fasting == "high" else 0.85
    if "registry_metadata_only" in directness or assessment.get("evidence_level") in METADATA_LEVELS:
        return 0.50
    if "disease_context_only" in flags:
        return 0.35
    return 0.75 if fasting == "moderate" else 0.50


def _source_contribution(assessment: dict[str, Any]) -> float:
    flags = list(assessment.get("uncertainty_flags") or [])
    level = assessment.get("evidence_level", "unknown_or_metadata_only")
    claim = assessment.get("claim_safety_level", "insufficient_evidence")
    q = EVIDENCE_LEVEL_BASE.get(level, 0.20)
    r = _relevance_factor(assessment, flags)
    u = _uncertainty_factor(flags)
    c = min(float(assessment.get("confidence_score", 0.3)), _confidence_cap(flags))
    m = CLAIM_MULTIPLIER.get(claim, 0.70)
    return q * r * u * c * m


def _weighted_top_k(contributions: list[float]) -> float:
    if not contributions:
        return 0.0
    ordered = sorted(contributions, reverse=True)[:3]
    weights = TOP_K_WEIGHTS[: len(ordered)]
    return sum(w * c for w, c in zip(weights, ordered)) / sum(weights)


def _observation_consistency(
    observations: list[dict[str, Any]],
    real_source_ids: set[str],
) -> float:
    non_mock = [o for o in observations if not o.get("is_mock")]
    if not non_mock:
        return 1.0
    linked = 0
    for obs in non_mock:
        sids = obs.get("source_ids") or []
        if sids and all(sid in real_source_ids for sid in sids):
            linked += 1
    if linked == 0:
        return 0.90
    return min(1.0, 0.92 + 0.08 * (linked / len(non_mock)))


def _ingredient_has_prohibited(
    assessments: list[dict[str, Any]],
    observations: list[dict[str, Any]],
) -> bool:
    for a in assessments:
        if a.get("claim_safety_level") == "prohibited_claim":
            return True
    for obs in observations:
        if classify_claim_safety_for_text(obs.get("statement", "")) == "prohibited_claim":
            return True
    return False


def _ingredient_has_unsafe_therapeutic(
    assessments: list[dict[str, Any]],
    observations: list[dict[str, Any]],
) -> bool:
    for a in assessments:
        if a.get("claim_safety_level") == "unsafe_therapeutic_claim":
            return True
    for obs in observations:
        if classify_claim_safety_for_text(obs.get("statement", "")) == "unsafe_therapeutic_claim":
            return True
    return False


def _collect_uncertainty_flags(assessments: list[dict[str, Any]]) -> list[str]:
    flags: set[str] = set()
    for a in assessments:
        flags.update(a.get("uncertainty_flags") or [])
    return sorted(flags)


def _worst_source_cap_0_1(a_real: list[dict[str, Any]]) -> float:
    cap = 1.0
    for a in a_real:
        if a.get("claim_safety_level") == "metadata_only":
            cap = min(cap, 0.34)
        if a.get("evidence_level") in METADATA_LEVELS:
            cap = min(cap, 0.34)
    return cap


def _check_strong_human_gates(
    a_real: list[dict[str, Any]],
    observations: list[dict[str, Any]],
    sources: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    failures: list[str] = []
    source_meta = {s["source_id"]: s for s in sources}

    if len(a_real) < 2:
        failures.append("SH-01: fewer than 2 non-mock sources")
    else:
        types: set[str] = set()
        ids_seen: set[str] = set()
        for a in a_real:
            sid = a["source_id"]
            if sid in ids_seen:
                failures.append(f"SH-01: duplicate source_id {sid}")
            ids_seen.add(sid)
            types.add(a.get("source_type", "unknown"))
            sm = source_meta.get(sid, {})
            pmid = sm.get("pmid")
            nct = sm.get("nct_id")
            if pmid or nct:
                types.add(f"ref:{pmid or nct}")
        if len(ids_seen) < 2:
            failures.append("SH-01: need 2 independent source_ids")

    rct_candidates = [
        a
        for a in a_real
        if a.get("evidence_level") in RCT_LEVELS
        and a.get("evidence_level") not in METADATA_LEVELS
    ]
    if not rct_candidates:
        failures.append("SH-02: no RCT or meta-analysis source")
    else:
        usable = [
            a
            for a in rct_candidates
            if "no_abstract" not in (a.get("uncertainty_flags") or [])
            and "metadata_only" not in (a.get("uncertainty_flags") or [])
            and a.get("claim_safety_level") not in ("metadata_only",)
        ]
        if not usable:
            failures.append("SH-03: no RCT/meta with usable abstract")

        title_only = [
            a
            for a in rct_candidates
            if "no_abstract" in (a.get("uncertainty_flags") or [])
            or float(a.get("confidence_score", 0)) < 0.50
        ]
        if rct_candidates and not usable and title_only:
            failures.append("SH-09: title-only RCT cannot satisfy strong gate")

    for a in a_real:
        if a.get("claim_safety_level") in DISQUALIFYING_CLAIM:
            failures.append(f"SH-04: disqualifying claim {a.get('claim_safety_level')}")
            break

    for a in a_real:
        if a.get("evidence_level") in METADATA_LEVELS and a in rct_candidates:
            failures.append("SH-05: registry/metadata cannot satisfy RCT gate")
            break

    for a in a_real:
        if "conflicting_evidence_possible" in (a.get("uncertainty_flags") or []):
            failures.append("SH-06: conflicting_evidence_possible present")
            break

    for a in a_real:
        if a.get("human_relevance") == "registry_only":
            failures.append("SH-07: registry_only human_relevance")
            break

    fasting_ok = any(
        (a.get("fasting_relevance") or "").lower() in ("moderate", "high") for a in a_real
    )
    if not fasting_ok:
        for obs in observations:
            if obs.get("is_mock"):
                continue
            if obs.get("observation_type") == "fasting_relevance":
                sids = obs.get("source_ids") or []
                if sids and all(s in {a["source_id"] for a in a_real} for s in sids):
                    fasting_ok = True
                    break
    if not fasting_ok:
        failures.append("SH-08: no moderate+ fasting relevance")

    return (len(failures) == 0, failures)


def _assign_band(s_raw: float, sh_passed: bool, a_real: list[dict[str, Any]]) -> str:
    if not a_real:
        return BAND_MOCK_NOT_SCORED
    if all(a.get("evidence_level") in METADATA_LEVELS for a in a_real):
        return BAND_METADATA
    score = s_raw * 100.0
    if score >= 75 and sh_passed:
        return BAND_STRONG
    if score >= 75 and not sh_passed:
        return BAND_MODERATE
    if score >= 55:
        return BAND_MODERATE
    if score >= 35:
        return BAND_WEAK
    return BAND_METADATA


def compute_evidence_score_v2(
    ingredient_id: str,
    *,
    evidence_quality_assessments: list[Mapping[str, Any] | Any] | None = None,
    grounded_observations: list[Mapping[str, Any] | Any] | None = None,
    evidence_sources: list[Mapping[str, Any] | Any] | None = None,
) -> EvidenceScoreV2Result:
    """
    Compute conservative evidence_score_v2 for one ingredient.

    Read-only: does not mutate input lists or dicts.
    """
    assessments = [_as_dict(a) for a in (evidence_quality_assessments or [])]
    observations = [_as_dict(o) for o in (grounded_observations or [])]
    sources = [_as_dict(s) for s in (evidence_sources or [])]

    ingredient_assessments = [a for a in assessments if a.get("ingredient_id") == ingredient_id]
    ingredient_obs = [o for o in observations if o.get("ingredient_id") == ingredient_id]
    mock_ids = _mock_source_ids_from_summaries(sources)

    a_real, a_mock = _split_pools(ingredient_assessments, mock_ids)
    rationale: list[str] = [
        f"evidence_v2 preview for {ingredient_id}; not used for canonical_v1 ranking.",
    ]

    mock_audit: float | None = None
    if a_mock:
        mock_contribs = [_source_contribution(a) for a in a_mock]
        mock_audit = min(MOCK_AUDIT_CAP_0_1, max(mock_contribs) if mock_contribs else 0.0)
        rationale.append(f"Mock pool audit-only max contribution: {mock_audit:.3f} (0–1 scale).")

    if not a_real:
        return EvidenceScoreV2Result(
            ingredient_id=ingredient_id,
            evidence_scoring_version=EVIDENCE_SCORING_VERSION,
            evidence_score_v2=None,
            band=BAND_MOCK_NOT_SCORED,
            display="Mock/demo only — not scored",
            mock_source_ids=sorted({a["source_id"] for a in a_mock}),
            real_source_ids=[],
            uncertainty_flags=_collect_uncertainty_flags(a_mock),
            rationale=rationale + ["No non-mock sources; numeric v2 withheld."],
            mock_audit_contribution_0_1=mock_audit,
        )

    if _ingredient_has_prohibited(ingredient_assessments, ingredient_obs):
        return EvidenceScoreV2Result(
            ingredient_id=ingredient_id,
            evidence_score_v2=0.0,
            band=BAND_PROHIBITED,
            claim_blocked=True,
            claim_block_reason="prohibited_claim_detected",
            mock_source_ids=sorted({a["source_id"] for a in a_mock}),
            real_source_ids=sorted({a["source_id"] for a in a_real}),
            uncertainty_flags=_collect_uncertainty_flags(ingredient_assessments),
            rationale=rationale + ["Prohibited claim detected; v2 score set to 0."],
            mock_audit_contribution_0_1=mock_audit,
        )

    contributions = [_source_contribution(a) for a in a_real]
    s_real = _weighted_top_k(contributions)
    real_ids = {a["source_id"] for a in a_real}
    o_factor = _observation_consistency(ingredient_obs, real_ids)
    s_raw = s_real * o_factor
    s_capped = min(s_raw, _worst_source_cap_0_1(a_real))

    claim_review = _ingredient_has_unsafe_therapeutic(ingredient_assessments, ingredient_obs)
    if claim_review:
        s_capped = min(s_capped, 0.25)
        rationale.append("Unsafe therapeutic claim present; capped at 25/100.")

    sh_passed, sh_failures = _check_strong_human_gates(a_real, ingredient_obs, sources)
    band = _assign_band(s_capped, sh_passed, a_real)
    ceiling = BAND_CEILING_0_1.get(band, 0.74)
    if band != BAND_STRONG or not sh_passed:
        ceiling = min(ceiling, BAND_CEILING_0_1[BAND_MODERATE] if not sh_passed and s_capped * 100 >= 75 else ceiling)
    s_final = min(s_capped, ceiling)
    score_100 = round(s_final * 100.0, 1)

    if band == BAND_METADATA:
        score_100 = min(score_100, 34.0)
    if claim_review:
        score_100 = min(score_100, 25.0)

    return EvidenceScoreV2Result(
        ingredient_id=ingredient_id,
        evidence_score_v2=score_100,
        band=band,
        claim_blocked=False,
        claim_review_required=claim_review,
        strong_human_gates_passed=sh_passed,
        strong_human_gate_failures=sh_failures,
        mock_source_ids=sorted({a["source_id"] for a in a_mock}),
        real_source_ids=sorted(real_ids),
        excluded_source_ids=sorted(mock_ids),
        uncertainty_flags=_collect_uncertainty_flags(ingredient_assessments),
        rationale=rationale
        + ([f"Strong-human gates failed: {', '.join(sh_failures)}"] if sh_failures else ["Strong-human gates passed."]),
        mock_audit_contribution_0_1=mock_audit,
    )
