"""Helpers for canonical_v1 golden baseline fixtures (Phase 11)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "golden" / "canonical_v1_ranked"
PHASE1_GOLDEN_PATH = FIXTURE_DIR / "phase1_ranked.json"
PHASE2_GOLDEN_PATH = FIXTURE_DIR / "phase2_ranked.json"

V2_FORBIDDEN_KEY_FRAGMENTS = (
    "evidence_score_v2",
    "evidence_v2_preview",
    "evidence_score_v2_shadow",
    "evidence_scoring_version",
    "total_score_experimental",
)

RANKED_ITEM_REQUIRED_KEYS = frozenset(
    {"ingredient_id", "rank", "recommendation", "dimension_scores"}
)


def round2(value: float) -> float:
    return round(float(value), 2)


def normalize_ranked_item(item: dict[str, Any]) -> dict[str, Any]:
    dims = item.get("dimension_scores") or {}
    normalized_dims = {
        k: round2(v) for k, v in dims.items() if isinstance(v, (int, float))
    }
    score = item.get("total_score", item.get("composite_score", 0))
    return {
        "ingredient_id": item["ingredient_id"],
        "rank": item.get("rank"),
        "total_score": round2(score),
        "composite_score": round2(item.get("composite_score", score)),
        "recommendation": item.get("recommendation"),
        "dimension_scores": normalized_dims,
    }


def normalize_ranked_list(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [normalize_ranked_item(i) for i in items]


def load_golden(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_phase1_golden() -> dict[str, Any]:
    return load_golden(PHASE1_GOLDEN_PATH)


def load_phase2_golden() -> dict[str, Any]:
    return load_golden(PHASE2_GOLDEN_PATH)


def assert_no_v2_fields(obj: Any, *, path: str = "response") -> None:
    """Fail if any dict key suggests evidence v2 / shadow scoring."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            key_lower = str(key).lower()
            for fragment in V2_FORBIDDEN_KEY_FRAGMENTS:
                assert fragment not in key_lower, (
                    f"Unexpected v2 field {path}.{key} (matches {fragment!r})"
                )
            assert_no_v2_fields(value, path=f"{path}.{key}")
    elif isinstance(obj, list):
        for index, item in enumerate(obj):
            assert_no_v2_fields(item, path=f"{path}[{index}]")


def scores_by_id(ranked_ingredients: list[dict[str, Any]]) -> dict[str, float]:
    return {i["ingredient_id"]: i["total_score"] for i in ranked_ingredients}
