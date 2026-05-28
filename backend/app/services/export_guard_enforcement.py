"""Runtime export/claim guard enforcement (Phase 15) — opt-in via ENABLE_EXPORT_CLAIM_GUARDS."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.compliance.export_claim_guard import validate_customer_facing_artifact
from app.core.config import get_settings
from app.schemas.export_claim_guard import ExportArtifact, GuardResult, GuardViolation


def export_guards_enabled() -> bool:
    return get_settings().enable_export_claim_guards


def _violation_payload(v: GuardViolation) -> dict[str, Any]:
    return {
        "code": v.code,
        "message": v.message,
        "severity": v.severity,
        "matched_text": v.matched_text,
    }


def guard_result_to_422_detail(result: GuardResult) -> dict[str, Any]:
    """Structured 422 body for blocked or review-required exports."""
    return {
        "message": "Export claim guard blocked this artefact.",
        "export_guard_enabled": True,
        "export_guard_passed": result.passed,
        "export_guard_blocked": result.blocked,
        "export_guard_review_required": result.review_required,
        "export_guard_violations": [_violation_payload(v) for v in result.violations],
        "export_guard_warnings": list(result.warnings),
        "customer_facing_allowed": result.customer_facing_allowed,
    }


def pass_headers(result: GuardResult) -> dict[str, str]:
    """Optional headers when guard passes (enabled mode only)."""
    return {
        "X-Export-Guard-Enabled": "true",
        "X-Export-Guard-Passed": "true",
        "X-Export-Guard-Blocked": "false",
        "X-Export-Guard-Review-Required": "false" if not result.review_required else "true",
        "X-Customer-Facing-Allowed": "true" if result.customer_facing_allowed else "false",
    }


def raise_if_guard_fails(result: GuardResult) -> None:
    if result.passed and not result.blocked and not result.review_required:
        return
    raise HTTPException(status_code=422, detail=guard_result_to_422_detail(result))


def enforce_markdown_export(markdown: str) -> dict[str, str] | None:
    """
    Validate report/dossier markdown when guards enabled.
    Returns pass headers or None when disabled. Raises HTTP 422 on failure.
    """
    if not export_guards_enabled():
        return None
    result = validate_customer_facing_artifact(markdown)
    raise_if_guard_fails(result)
    return pass_headers(result)


def enforce_formula_export(formulas: list[dict[str, Any]]) -> dict[str, str] | None:
    """Validate all formula concepts when guards enabled."""
    if not export_guards_enabled():
        return None
    last_passed: GuardResult | None = None
    for formula in formulas:
        claims = [str(c) for c in (formula.get("suggested_claims") or [])]
        rationale = str(formula.get("rationale") or "")
        variant = str(formula.get("variant_name") or "")
        text = "\n".join(part for part in (rationale, variant, *claims) if part)
        artifact = ExportArtifact(text=text, claims=claims)
        result = validate_customer_facing_artifact(artifact)
        raise_if_guard_fails(result)
        last_passed = result
    if last_passed is None:
        last_passed = validate_customer_facing_artifact(
            ExportArtifact(text="", claims=[]),
            require_australian_disclaimer=False,
        )
    return pass_headers(last_passed)
