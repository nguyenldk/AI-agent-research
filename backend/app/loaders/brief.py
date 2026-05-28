"""Load product brief from docs/product."""

import hashlib
import re
from pathlib import Path
from typing import Any


class LoaderError(Exception):
    """Raised when a required docs file cannot be loaded."""


def _parse_bullet_section(text: str, header: str) -> list[str]:
    pattern = rf"{re.escape(header)}:\s*\n((?:- .+\n?)+)"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return []
    return [
        line.strip().lstrip("- ").strip()
        for line in match.group(1).strip().splitlines()
        if line.strip().startswith("-")
    ]


def load_product_brief(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise LoaderError(f"Product brief not found: {path}")
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        raise LoaderError(f"Product brief is empty: {path}")

    content_hash = hashlib.sha256(raw.encode()).hexdigest()[:16]
    target_benefits = _parse_bullet_section(raw, "Target benefits")
    constraints = _parse_bullet_section(raw, "Product constraints")
    claims_to_avoid = _parse_bullet_section(raw, "Claims to avoid")

    if not target_benefits:
        raise LoaderError(f"Product brief missing 'Target benefits' section: {path}")
    if not constraints:
        raise LoaderError(f"Product brief missing 'Product constraints' section: {path}")

    market_match = re.search(r"Market:\s*\n?-?\s*(.+)", raw, re.IGNORECASE)
    market = market_match.group(1).strip() if market_match else "Australia"

    product_match = re.search(r"Product:\s*\n?-?\s*(.+)", raw, re.IGNORECASE)
    product = product_match.group(1).strip() if product_match else "Fasting-compatible powder drink"

    positioning_match = re.search(
        r"Desired brand positioning:\s*\n?-?\s*(.+)", raw, re.IGNORECASE
    )
    positioning = positioning_match.group(1).strip() if positioning_match else ""

    return {
        "product": product,
        "market": market,
        "target_benefits": target_benefits,
        "constraints": constraints,
        "claims_to_avoid": claims_to_avoid,
        "brand_positioning": positioning,
        "format": "either",
        "content_hash": content_hash,
        "source_path": str(path),
    }
