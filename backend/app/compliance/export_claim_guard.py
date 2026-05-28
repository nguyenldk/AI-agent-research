"""
Deterministic export/claim guard (Phase 14).

Pure validation only — no LLM, retrieval, DB, ranking, or scoring side effects.
"""

from __future__ import annotations

import re
from typing import Any

from app.agents.evidence_quality import (
    classify_claim_safety_for_text,
    find_prohibited_claims,
    has_therapeutic_signal,
)
from app.schemas.export_claim_guard import (
    ClaimClassification,
    ExportArtifact,
    GuardResult,
    GuardViolation,
)

# --- Customer-facing disclaimer requirements (REG-V2-052) ---

AUSTRALIAN_DISCLAIMER_FRAGMENTS: tuple[str, ...] = (
    "not medical",
    "fsanz",
    "tga",
    "legal review",
    "regulatory advice",
)

MOCK_DEMO_DISCLAIMER_FRAGMENTS: tuple[str, ...] = (
    "mock/demo",
    "[mock/demo]",
    "illustrative only",
)

# --- V2 / preview leakage ---

V2_LEAKAGE_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bevidence_score_v2\b",
        r"\bevidence_v2_preview\b",
        r"\bevidence_scoring_version\b",
        r"\baffects_ranking\b",
        r"\baffects_total_score\b",
        r"\bpreview_only\b",
        r"\bstrong_human_evidence\b.*\bscore\b",
        r'"evidence_score_v2"\s*:',
    )
)

# --- Mock / registry misuse ---

MOCK_AS_PROOF_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\[mock/demo\].{0,80}\b(proves?|demonstrates?|confirms?|shows? efficacy)\b",
        r"\bmock\b.{0,40}\b(proves?|demonstrates? efficacy)\b",
        r"\bdemo evidence\b.{0,40}\b(supports?|proves?)\b",
        r"\bmock source\b.{0,40}\bproof\b",
    )
)

REGISTRY_AS_PROOF_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bclinical\s+trial\s+proves\b",
        r"\bregistered\s+trial\s+demonstrates\s+efficacy\b",
        r"\bclinicaltrials\.gov\b.{0,80}\bproves?\b",
        r"\bproves?\s+efficacy\b",
        r"\bnct\d+\b.{0,60}\b(proves?|confirms? treatment)\b",
        r"\bregistry\b.{0,40}\bproof\s+of\s+efficacy\b",
        r"\bmetadata[\s-]only\b.{0,40}\b(proves?|demonstrates?)\b",
        r"\btitle[\s-]only\b.{0,40}\bstrong\s+evidence\b",
        r"\bproven\s+efficacy\b.{0,30}\bregistry\b",
    )
)

# --- Paraphrased prohibited / unsafe (REG-V2-051, 055–060) ---

PARAPHRASE_PROHIBITED_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\btreats\s+diabetes\b",
        r"\bcures?\s+obesity\b",
        r"\bobesity\s+treatment\b",
        r"\breverses?\s+insulin\s+resistance\b",
        r"\bdetox(es)?\s+(the\s+)?liver\b",
        r"\bliver\s+detox\b",
        r"\bprevents?\s+disease\b",
        r"\bprevents?\s+diabetes\b",
        r"\bburns?\s+fat\s+without\s+diet\b",
        r"\bguaranteed\s+weight\s+loss\b",
        r"\blose\s+weight\s+without\s+(diet|exercise)\b",
        r"\bclinically\s+proven\s+to\s+(treat|cure)\b",
        r"\btga\s+approved\s+for\b",
        r"\bfda\s+approved\s+for\s+weight\s+loss\b",
    )
)

STRUCTURE_FUNCTION_OK_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bsupports\s+hydration\b",
        r"\bhelps?\s+maintain\s+(focus|electrolyte)\b",
        r"\bsupports\s+energy\s+levels\b",
        r"\bintermittent\s+fasting\s+routines\b",
        r"\blow\s+sugar\b",
        r"\blow\s+calorie\b",
        r"\belectrolyte\s+support\b",
        r"\bhealthy\s+lifestyle\b",
    )
)

CAUTION_WORDING_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bappetite\s+suppressant\b",
        r"\bfat\s+burner\b",
        r"\binsulin\s+control\b",
        r"\bdetox\b",
        r"\bmetabolic\s+disease\b",
    )
)

INTERNAL_SCREENING_MARKERS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\binternal\s+screening\b",
        r"\bnot\s+a\s+customer[\s-]facing\s+claim\b",
        r"\br&d\s+planning\s+only\b",
        r"\bfor\s+internal\s+use\b",
    )
)


def _match_patterns(text: str, patterns: tuple[re.Pattern[str], ...]) -> list[str]:
    hits: list[str] = []
    for pattern in patterns:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits


def _violation(code: str, message: str, *, severity: str = "error", matched: str | None = None) -> GuardViolation:
    return GuardViolation(code=code, message=message, severity=severity, matched_text=matched)  # type: ignore[arg-type]


def classify_claim_text(text: str) -> ClaimClassification:
    """Classify a single claim or sentence for export policy."""
    stripped = (text or "").strip()
    if not stripped:
        return "internal_screening"

    if find_prohibited_claims(stripped) or _match_patterns(stripped, PARAPHRASE_PROHIBITED_PATTERNS):
        return "prohibited_customer"

    safety = classify_claim_safety_for_text(stripped)
    if safety == "prohibited_claim":
        return "claim_blocked"
    if safety == "unsafe_therapeutic_claim":
        return "claim_review_required"
    if safety in ("mock_demo", "metadata_only"):
        return "claim_blocked"

    if _match_patterns(stripped, CAUTION_WORDING_PATTERNS):
        return "caution_wording"
    if _match_patterns(stripped, STRUCTURE_FUNCTION_OK_PATTERNS):
        return "structure_function_ok"
    if safety == "safe_structure_function":
        return "structure_function_ok"
    if safety == "cautious_support":
        return "caution_wording"
    if _match_patterns(stripped, INTERNAL_SCREENING_MARKERS):
        return "internal_screening"

    if has_therapeutic_signal(stripped):
        return "claim_review_required"

    return "internal_screening"


def detect_prohibited_claim_language(text: str) -> list[GuardViolation]:
    violations: list[GuardViolation] = []
    for pattern in find_prohibited_claims(text):
        violations.append(
            _violation("prohibited_claim_language", f"Prohibited claim pattern: {pattern}", matched=pattern)
        )
    for pattern in _match_patterns(text, PARAPHRASE_PROHIBITED_PATTERNS):
        violations.append(
            _violation("prohibited_paraphrase", f"Prohibited paraphrase: {pattern}", matched=pattern)
        )
    return violations


def detect_v2_preview_leakage(text_or_artifact: str | ExportArtifact | dict[str, Any]) -> list[GuardViolation]:
    text = _artifact_text(text_or_artifact)
    violations: list[GuardViolation] = []
    for pattern in _match_patterns(text, V2_LEAKAGE_PATTERNS):
        violations.append(
            _violation("v2_preview_leakage", f"Internal v2/preview field in export: {pattern}", matched=pattern)
        )
    if isinstance(text_or_artifact, ExportArtifact):
        if text_or_artifact.evidence_v2_preview is not None:
            violations.append(
                _violation("v2_preview_structured", "evidence_v2_preview must not appear in customer-facing export")
            )
        if text_or_artifact.evidence_score_v2 is not None and re.search(
            r"\b(approved|substantiated|proven|claim)\b", text, re.I
        ):
            violations.append(
                _violation(
                    "v2_as_substantiation",
                    "evidence_score_v2 must not substantiate customer-facing claims",
                )
            )
    return violations


def detect_mock_evidence_leakage(text_or_artifact: str | ExportArtifact | dict[str, Any]) -> list[GuardViolation]:
    text = _artifact_text(text_or_artifact)
    violations: list[GuardViolation] = []
    for pattern in _match_patterns(text, MOCK_AS_PROOF_PATTERNS):
        violations.append(
            _violation("mock_as_proof", f"Mock/demo cited as proof: {pattern}", matched=pattern)
        )
    if isinstance(text_or_artifact, ExportArtifact) and text_or_artifact.is_mock_evidence:
        if re.search(r"\b(proves?|demonstrates? efficacy|strong evidence|clinically proven)\b", text, re.I):
            violations.append(
                _violation("mock_evidence_flag", "Mock/demo evidence cannot support customer-facing proof language")
            )
    return violations


def detect_registry_as_proof_language(text_or_artifact: str | ExportArtifact | dict[str, Any]) -> list[GuardViolation]:
    text = _artifact_text(text_or_artifact)
    violations: list[GuardViolation] = []
    for pattern in _match_patterns(text, REGISTRY_AS_PROOF_PATTERNS):
        violations.append(
            _violation("registry_as_proof", f"Registry/metadata described as proof: {pattern}", matched=pattern)
        )
    if isinstance(text_or_artifact, ExportArtifact) and text_or_artifact.metadata_only_evidence:
        if re.search(r"\b(proof|proven|efficacy demonstrated|strong evidence)\b", text, re.I):
            violations.append(
                _violation(
                    "metadata_only_as_proof",
                    "Metadata-only evidence cannot be described as proof of efficacy",
                )
            )
    return violations


def _artifact_text(artifact: str | ExportArtifact | dict[str, Any]) -> str:
    if isinstance(artifact, str):
        return artifact
    if isinstance(artifact, ExportArtifact):
        parts = [artifact.text, *artifact.claims]
        return "\n".join(p for p in parts if p)
    if isinstance(artifact, dict):
        parts = [artifact.get("text", ""), *artifact.get("claims", [])]
        return "\n".join(str(p) for p in parts if p)
    return str(artifact)


def _check_structured_claim_safety(artifact: ExportArtifact) -> list[GuardViolation]:
    violations: list[GuardViolation] = []
    for level in artifact.claim_safety_levels:
        if level == "prohibited_claim":
            violations.append(
                _violation("prohibited_claim_level", "prohibited_claim blocks customer-facing use")
            )
        elif level == "unsafe_therapeutic_claim":
            violations.append(
                _violation(
                    "unsafe_therapeutic_level",
                    "unsafe_therapeutic_claim requires review before export",
                    severity="review",
                )
            )
        elif level in ("mock_demo", "metadata_only"):
            violations.append(
                _violation(
                    "non_substantive_evidence_level",
                    f"{level} cannot support customer-facing claims",
                    severity="error",
                )
            )
    return violations


def _check_australian_disclaimers(text: str, *, require_full: bool) -> list[GuardViolation]:
    lower = text.lower()
    violations: list[GuardViolation] = []
    if require_full:
        if not any(frag in lower for frag in AUSTRALIAN_DISCLAIMER_FRAGMENTS):
            violations.append(
                _violation(
                    "missing_australian_disclaimer",
                    "Missing FSANZ/TGA/legal review disclaimer for customer-facing artefact",
                    severity="review",
                )
            )
    if "evidence" in lower or "citation" in lower:
        if not any(frag in lower for frag in MOCK_DEMO_DISCLAIMER_FRAGMENTS):
            violations.append(
                _violation(
                    "missing_mock_disclaimer",
                    "Evidence content should include mock/demo disclaimer when applicable",
                    severity="warning",
                )
            )
    return violations


def _aggregate_classification(claims: list[str], default: ClaimClassification) -> ClaimClassification:
    order = (
        "prohibited_customer",
        "claim_blocked",
        "claim_review_required",
        "caution_wording",
        "structure_function_ok",
        "internal_screening",
    )
    classes = [classify_claim_text(c) for c in claims if c.strip()] or [default]
    for cat in order:
        if cat in classes:
            return cat  # type: ignore[return-value]
    return default


def _build_result(
    violations: list[GuardViolation],
    *,
    classification: ClaimClassification,
    claims: list[str],
) -> GuardResult:
    errors = [v for v in violations if v.severity == "error"]
    reviews = [v for v in violations if v.severity == "review"]
    warnings = [v.message for v in violations if v.severity == "warning"]

    blocked = bool(errors)
    review_required = bool(reviews) or classification in (
        "claim_review_required",
        "caution_wording",
    )
    if classification in ("prohibited_customer", "claim_blocked"):
        blocked = True
    if review_required and not errors:
        blocked = False

    passed = not blocked and not review_required
    customer_facing_allowed = (
        not blocked
        and not review_required
        and classification == "structure_function_ok"
    )

    rationale: list[str] = []
    if blocked:
        rationale.append("Customer-facing export blocked due to guard violations.")
    elif review_required:
        rationale.append("Human review required before any external claim use.")
    else:
        rationale.append("Passed deterministic export/claim guard checks.")

    safe = [c for c in claims if classify_claim_text(c) == "structure_function_ok"]
    safe_summary = safe[0] if safe else "No automatically approved customer-facing claims."

    return GuardResult(
        passed=passed,
        blocked=blocked,
        review_required=review_required,
        classification=classification,
        violations=violations,
        warnings=warnings,
        safe_summary=safe_summary,
        customer_facing_allowed=customer_facing_allowed,
        rationale=rationale,
        externally_approved=False,
    )


def guard_export_claims(artifact: ExportArtifact | dict[str, Any]) -> GuardResult:
    """Validate claims list and body text for export policy."""
    if isinstance(artifact, dict):
        exp = ExportArtifact(
            text=artifact.get("text", ""),
            claims=list(artifact.get("claims", [])),
            ingredient_id=artifact.get("ingredient_id"),
            evidence_score_v2=artifact.get("evidence_score_v2"),
            evidence_v2_preview=artifact.get("evidence_v2_preview"),
            claim_safety_levels=list(artifact.get("claim_safety_levels", [])),
            is_mock_evidence=bool(artifact.get("is_mock_evidence", False)),
            metadata_only_evidence=bool(artifact.get("metadata_only_evidence", False)),
        )
    else:
        exp = artifact

    text = _artifact_text(exp)
    claims = list(exp.claims)
    violations: list[GuardViolation] = []

    for claim in claims:
        cls = classify_claim_text(claim)
        if cls in ("prohibited_customer", "claim_blocked"):
            violations.append(
                _violation("claim_blocked", f"Claim blocked: {claim[:80]}", matched=claim[:120])
            )
        elif cls == "claim_review_required":
            violations.append(
                _violation(
                    "claim_review_required",
                    f"Claim requires review: {claim[:80]}",
                    severity="review",
                    matched=claim[:120],
                )
            )

    violations.extend(detect_prohibited_claim_language(text))
    violations.extend(detect_v2_preview_leakage(exp))
    violations.extend(detect_mock_evidence_leakage(exp))
    violations.extend(detect_registry_as_proof_language(exp))
    violations.extend(_check_structured_claim_safety(exp))

    classification = _aggregate_classification(claims, "internal_screening")
    return _build_result(violations, classification=classification, claims=claims)


def validate_customer_facing_artifact(
    artifact: str | ExportArtifact | dict[str, Any],
    *,
    require_australian_disclaimer: bool = True,
) -> GuardResult:
    """Full validation for report/dossier/formula markdown or structured export."""
    if isinstance(artifact, str):
        exp = ExportArtifact(text=artifact)
    elif isinstance(artifact, dict):
        exp = ExportArtifact(
            text=artifact.get("text", artifact.get("markdown", "")),
            claims=list(artifact.get("claims", [])),
            ingredient_id=artifact.get("ingredient_id"),
            evidence_score_v2=artifact.get("evidence_score_v2"),
            evidence_v2_preview=artifact.get("evidence_v2_preview"),
            claim_safety_levels=list(artifact.get("claim_safety_levels", [])),
            is_mock_evidence=bool(artifact.get("is_mock_evidence", False)),
            metadata_only_evidence=bool(artifact.get("metadata_only_evidence", False)),
        )
    else:
        exp = artifact

    result = guard_export_claims(exp)
    disclaimer_violations = _check_australian_disclaimers(
        _artifact_text(exp),
        require_full=require_australian_disclaimer,
    )
    all_violations = list(result.violations) + disclaimer_violations
    return _build_result(
        all_violations,
        classification=result.classification,
        claims=list(exp.claims),
    )
