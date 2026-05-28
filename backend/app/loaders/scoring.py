"""Load scoring rubric metadata from docs/scoring."""

from pathlib import Path
from typing import Any

from app.loaders.brief import LoaderError
from app.scoring.weights import CANONICAL_WEIGHTS, validate_weights


def load_scoring_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise LoaderError(f"Scoring rubric not found: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise LoaderError(f"Scoring rubric is empty: {path}")
    if "Ingredient Scoring Rubric" not in text:
        raise LoaderError(f"Scoring rubric missing expected heading: {path}")

    weights = validate_weights()
    return {
        "source_path": str(path),
        "canonical": True,
        "weights": dict(weights),
        "rubric_excerpt_present": True,
        "version": "1.0.0",
    }
