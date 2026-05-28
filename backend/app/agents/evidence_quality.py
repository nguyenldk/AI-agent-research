"""Deterministic evidence quality, claim safety, and uncertainty classification (Phase 6)."""

from __future__ import annotations

import re
from typing import Literal

from app.retrieval.schemas import EvidenceSource

EvidenceLevel = Literal[
    "systematic_review_or_meta_analysis",
    "randomized_controlled_trial",
    "human_clinical_study",
    "observational_human_study",
    "mechanistic_human_evidence",
    "animal_or_in_vitro",
    "registry_record",
    "review_or_background",
    "unknown_or_metadata_only",
    "mock_demo",
]

ClaimSafetyLevel = Literal[
    "safe_structure_function",
    "cautious_support",
    "insufficient_evidence",
    "unsafe_therapeutic_claim",
    "prohibited_claim",
    "metadata_only",
    "mock_demo",
]

StudyType = Literal[
    "systematic_review",
    "meta_analysis",
    "randomized_controlled_trial",
    "clinical_trial",
    "observational",
    "registry_listing",
    "narrative_review",
    "mechanistic",
    "animal_or_in_vitro",
    "unknown",
    "mock_demo",
]

PROHIBITED_CLAIM_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bproven\b",
        r"\bclinically\s+proven\b",
        r"\bcures?\b",
        r"\bcure\b",
        r"\btreats\b",
        r"\btreatment\b",
        r"\btherapeutic\s+treatment\b",
        r"\bprevents?\s+disease\b",
        r"\bprevents?\s+diabetes\b",
        r"\breverses?\s+diabetes\b",
        r"\breverses?\s+insulin\s+resistance\b",
        r"\breverses?\b",
        r"\bguaranteed\b",
        r"\bguarantees\b",
        r"\bguaranteed\s+weight\s+loss\b",
        r"\bweight\s+loss\s+guaranteed\b",
        r"\bburns?\s+fat\s+without\s+diet\b",
        r"\bdetoxes?\s+liver\b",
        r"\bclinically\s+proven\s+cure\b",
        r"\bmedical\s+cure\b",
    )
)

THERAPEUTIC_SIGNAL_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\btreats\b",
        r"\btreatment\s+for\b",
        r"\btherapy\s+for\b",
        r"\bdisease\s+management\b",
        r"\bprescription\b",
    )
)

FASTING_CONTEXT_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bfasting\b",
        r"\bintermittent\s+fasting\b",
        r"\bhydration\b",
        r"\belectrolyte\b",
        r"\bfasting[\s-]compatible\b",
    )
)

DISEASE_CONTEXT_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bdiabetes\b",
        r"\btype\s+2\s+diabetes\b",
        r"\bobesity\s+treatment\b",
        r"\bcancer\b",
        r"\bcardiovascular\s+disease\b",
    )
)

HUMAN_STUDY_TITLE_PATTERNS: tuple[tuple[re.Pattern[str], EvidenceLevel, StudyType, float], ...] = (
    (re.compile(r"\bsystematic\s+review\b", re.I), "systematic_review_or_meta_analysis", "systematic_review", 0.55),
    (re.compile(r"\bmeta[\s-]?analysis\b", re.I), "systematic_review_or_meta_analysis", "meta_analysis", 0.55),
    (re.compile(r"\brandomi[sz]ed\b", re.I), "randomized_controlled_trial", "randomized_controlled_trial", 0.52),
    (re.compile(r"\brct\b", re.I), "randomized_controlled_trial", "randomized_controlled_trial", 0.50),
    (re.compile(r"\bclinical\s+trial\b", re.I), "human_clinical_study", "clinical_trial", 0.48),
    (re.compile(r"\bobservational\b", re.I), "observational_human_study", "observational", 0.42),
    (re.compile(r"\bcohort\b", re.I), "observational_human_study", "observational", 0.40),
    (re.compile(r"\bmechanistic\b", re.I), "mechanistic_human_evidence", "mechanistic", 0.38),
    (re.compile(r"\banimal\b|\bin\s+vitro\b|\bmice\b|\brat\b", re.I), "animal_or_in_vitro", "animal_or_in_vitro", 0.32),
)


def find_prohibited_claims(text: str) -> list[str]:
    """Return matched prohibited phrase patterns in text."""
    hits: list[str] = []
    for pattern in PROHIBITED_CLAIM_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits


def has_therapeutic_signal(text: str) -> bool:
    return any(p.search(text) for p in THERAPEUTIC_SIGNAL_PATTERNS)


def has_fasting_context(text: str) -> bool:
    return any(p.search(text) for p in FASTING_CONTEXT_PATTERNS)


def has_disease_context(text: str) -> bool:
    return any(p.search(text) for p in DISEASE_CONTEXT_PATTERNS)


def _combined_text(source: EvidenceSource) -> str:
    parts = [source.title, source.abstract_or_summary or "", source.citation_text]
    return " ".join(p for p in parts if p)


def _has_usable_abstract(source: EvidenceSource) -> bool:
    abstract = (source.abstract_or_summary or "").strip()
    if not abstract:
        return False
    if abstract.lower().startswith("[mock/demo]"):
        return True
    return len(abstract) >= 40


def classify_evidence_level(source: EvidenceSource) -> EvidenceLevel:
    if source.is_mock:
        return "mock_demo"
    if source.source_type == "clinical_trials":
        return "registry_record"
    text = _combined_text(source)
    if source.source_type == "pubmed" and not _has_usable_abstract(source):
        return "unknown_or_metadata_only"
    if source.source_type in ("review", "guideline"):
        return "review_or_background"
    for pattern, level, _study, _conf in HUMAN_STUDY_TITLE_PATTERNS:
        if pattern.search(text):
            return level
    if source.source_type == "pubmed":
        return "unknown_or_metadata_only"
    return "review_or_background"


def classify_study_type(source: EvidenceSource, evidence_level: EvidenceLevel) -> StudyType:
    if evidence_level == "mock_demo":
        return "mock_demo"
    if evidence_level == "registry_record":
        return "registry_listing"
    text = _combined_text(source)
    for pattern, _level, study, _conf in HUMAN_STUDY_TITLE_PATTERNS:
        if pattern.search(text):
            return study
    if evidence_level == "review_or_background":
        return "narrative_review"
    return "unknown"


def detect_uncertainty_flags(
    source: EvidenceSource,
    evidence_level: EvidenceLevel,
    *,
    retrieval_mode: str,
) -> list[str]:
    flags: list[str] = []
    text = _combined_text(source)

    if source.is_mock:
        flags.append("mock_source")
    if evidence_level == "registry_record":
        flags.append("metadata_only")
        flags.append("trial_not_completed")
    if evidence_level == "unknown_or_metadata_only":
        flags.append("metadata_only")
    if source.source_type == "pubmed" and not _has_usable_abstract(source):
        flags.append("no_abstract")
    if evidence_level in (
        "registry_record",
        "unknown_or_metadata_only",
        "review_or_background",
        "animal_or_in_vitro",
    ):
        flags.append("no_human_data_detected")
    if has_disease_context(text) and not has_fasting_context(text):
        flags.append("disease_context_only")
    if not has_fasting_context(text) and evidence_level not in ("mock_demo",):
        flags.append("non_fasting_context")
    if source.safety_relevance and "signal" in (source.safety_relevance or "").lower():
        flags.append("safety_signal_possible")
    if "dose" not in text.lower() and evidence_level not in ("registry_record", "mock_demo"):
        flags.append("dose_not_established")
    flags.append("formulation_context_missing")
    if retrieval_mode == "disabled":
        flags.append("metadata_only")
    return sorted(set(flags))


def compute_confidence_score(
    evidence_level: EvidenceLevel,
    flags: list[str],
    *,
    retrieval_mode: str,
    base_from_title: float | None = None,
) -> float:
    if retrieval_mode == "disabled":
        return 0.0
    if evidence_level == "mock_demo":
        return 0.35
    if "prohibited_claim" in flags:
        return 0.1

    score = base_from_title if base_from_title is not None else 0.30
    level_bases: dict[EvidenceLevel, float] = {
        "systematic_review_or_meta_analysis": 0.55,
        "randomized_controlled_trial": 0.52,
        "human_clinical_study": 0.48,
        "observational_human_study": 0.42,
        "mechanistic_human_evidence": 0.38,
        "animal_or_in_vitro": 0.32,
        "registry_record": 0.28,
        "review_or_background": 0.35,
        "unknown_or_metadata_only": 0.25,
        "mock_demo": 0.35,
    }
    score = max(score, level_bases.get(evidence_level, 0.25))

    if "metadata_only" in flags:
        score = min(score, 0.32)
    if "no_abstract" in flags:
        score = min(score, 0.30)
    if "mock_source" in flags:
        score = 0.35
    if "no_human_data_detected" in flags and evidence_level == "registry_record":
        score = min(score, 0.28)

    return round(min(0.60, max(0.0, score)), 2)


def classify_claim_safety(
    source: EvidenceSource,
    evidence_level: EvidenceLevel,
    flags: list[str],
) -> ClaimSafetyLevel:
    text = _combined_text(source)
    if find_prohibited_claims(text):
        return "prohibited_claim"
    if source.is_mock or evidence_level == "mock_demo":
        return "mock_demo"
    if evidence_level == "registry_record":
        return "metadata_only"
    if evidence_level == "unknown_or_metadata_only":
        return "metadata_only"
    if has_therapeutic_signal(text):
        return "unsafe_therapeutic_claim"
    if evidence_level in (
        "randomized_controlled_trial",
        "human_clinical_study",
        "systematic_review_or_meta_analysis",
    ):
        if has_fasting_context(text):
            return "cautious_support"
        return "insufficient_evidence"
    if has_fasting_context(text) and evidence_level == "review_or_background":
        return "cautious_support"
    if any(w in text.lower() for w in ("hydration", "electrolyte", "supports hydration")):
        return "safe_structure_function"
    return "insufficient_evidence"


def classify_claim_safety_for_text(text: str) -> ClaimSafetyLevel:
    """Classify arbitrary text (e.g. observations) for claim safety."""
    if find_prohibited_claims(text):
        return "prohibited_claim"
    if has_therapeutic_signal(text):
        return "unsafe_therapeutic_claim"
    if "insufficient" in text.lower() or "not assessed" in text.lower():
        return "insufficient_evidence"
    if "metadata only" in text.lower() or "not proof of efficacy" in text.lower():
        return "metadata_only"
    if any(p in text.lower() for p in ("supports hydration", "may support fasting", "screening evidence")):
        return "cautious_support" if "may" in text.lower() else "safe_structure_function"
    return "cautious_support"


def _title_confidence_hint(source: EvidenceSource) -> float | None:
    text = _combined_text(source)
    for _pattern, _level, _study, conf in HUMAN_STUDY_TITLE_PATTERNS:
        if _pattern.search(text):
            return conf
    return None


def assess_source_quality(
    source: EvidenceSource,
    *,
    ingredient_id: str,
    ingredient_name: str,
    retrieval_mode: str,
) -> dict:
    """Build one EvidenceQualityAssessment dict for a source."""
    evidence_level = classify_evidence_level(source)
    study_type = classify_study_type(source, evidence_level)
    flags = detect_uncertainty_flags(source, evidence_level, retrieval_mode=retrieval_mode)
    confidence = compute_confidence_score(
        evidence_level,
        flags,
        retrieval_mode=retrieval_mode,
        base_from_title=_title_confidence_hint(source),
    )
    claim_safety = classify_claim_safety(source, evidence_level, flags)
    if claim_safety == "prohibited_claim":
        flags = sorted(set(flags + ["conflicting_evidence_possible"]))

    human_relevance = "low"
    if evidence_level in (
        "randomized_controlled_trial",
        "human_clinical_study",
        "observational_human_study",
        "systematic_review_or_meta_analysis",
    ):
        human_relevance = "moderate"
    elif evidence_level == "registry_record":
        human_relevance = "registry_only"

    fasting_rel = "low"
    if has_fasting_context(_combined_text(source)):
        fasting_rel = "moderate"
    if source.fasting_relevance and "screening" not in (source.fasting_relevance or ""):
        fasting_rel = "moderate"

    safety_rel = source.safety_relevance or (
        "registry_screening" if source.source_type == "clinical_trials" else "not_assessed"
    )

    directness = "low"
    if evidence_level in ("randomized_controlled_trial", "human_clinical_study"):
        directness = "moderate" if has_fasting_context(_combined_text(source)) else "low"
    elif evidence_level == "registry_record":
        directness = "registry_metadata_only"

    limitations: list[str] = []
    if evidence_level == "registry_record":
        limitations.append("Registry listing is not proof of efficacy or safety outcomes.")
    if evidence_level == "unknown_or_metadata_only":
        limitations.append("Bibliographic metadata only; no full-text efficacy assessment.")
    if source.is_mock:
        limitations.append("Mock/demo source — not bibliographic evidence.")

    return {
        "assessment_id": f"{ingredient_id}:{source.source_id}",
        "ingredient_id": ingredient_id,
        "ingredient_name": ingredient_name,
        "source_id": source.source_id,
        "source_type": source.source_type,
        "evidence_level": evidence_level,
        "study_type": study_type,
        "human_relevance": human_relevance,
        "fasting_relevance": fasting_rel,
        "safety_relevance": safety_rel,
        "directness": directness,
        "confidence_score": confidence,
        "limitations": limitations,
        "claim_safety_level": claim_safety,
        "uncertainty_flags": flags,
        "is_mock": source.is_mock,
    }


def assess_sources_for_ingredient(
    sources: list[EvidenceSource],
    *,
    ingredient_id: str,
    ingredient_name: str,
    retrieval_mode: str,
) -> list[dict]:
    """Assess all sources for one ingredient; empty when retrieval disabled."""
    if retrieval_mode == "disabled":
        return []
    return [
        assess_source_quality(
            source,
            ingredient_id=ingredient_id,
            ingredient_name=ingredient_name,
            retrieval_mode=retrieval_mode,
        )
        for source in sources
    ]


def validate_observation_claim_safety(statement: str) -> list[str]:
    """Return warnings when observation text has unsafe claim classification."""
    level = classify_claim_safety_for_text(statement)
    if level in ("prohibited_claim", "unsafe_therapeutic_claim"):
        return [f"Observation claim safety: {level}"]
    return []
