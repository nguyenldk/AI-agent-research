"""Load Australian compliance guardrails from docs/compliance."""

import re
from pathlib import Path
from typing import Any

from app.loaders.brief import LoaderError


def _extract_bullets(text: str, section_header: str) -> list[str]:
    parts = re.split(r"^##\s+", text, flags=re.MULTILINE)
    for part in parts:
        if part.strip().lower().startswith(section_header.lower()):
            lines = part.split("\n")[1:]
            return [
                ln.strip().lstrip("- ").strip()
                for ln in lines
                if ln.strip().startswith("-")
            ]
    return []


def load_compliance_rules(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise LoaderError(f"Compliance guardrails not found: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise LoaderError(f"Compliance guardrails file is empty: {path}")

    avoid_disease = _extract_bullets(text, "Avoid disease claims")
    if not avoid_disease:
        raise LoaderError(
            f"Compliance guardrails missing 'Avoid disease claims' content: {path}"
        )

    return {
        "source_path": str(path),
        "disclaimer": "Compliance output is risk screening only, not legal advice.",
        "avoid_disease_claims": avoid_disease,
        "avoid_weight_loss_claims": _extract_bullets(text, "Avoid exaggerated weight-loss claims"),
        "safer_language": _extract_bullets(text, "Use safer language"),
        "higher_risk_wording": _extract_bullets(text, "Flag higher-risk wording"),
        "claim_classifications": [
            "nutrition_content_claim",
            "general_level_health_claim",
            "high_level_health_claim",
            "therapeutic_claim_risk",
            "disease_claim_risk",
            "misleading_or_unsupported_claim",
        ],
        "require_professional_review": True,
        "version": "1.0.0",
    }
