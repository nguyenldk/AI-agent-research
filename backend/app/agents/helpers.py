"""Shared mock-data helpers for agent modules."""

from typing import Any


def mapped_benefits(category: str, proposed_function: str) -> list[str]:
    pf = (proposed_function or "").lower()
    cat = (category or "").lower()
    benefits: list[str] = []
    if "hydration" in pf or "electrolyte" in cat:
        benefits.append("hydration")
    if "energy" in pf or "stimulant" in cat:
        benefits.extend(["clean energy", "mental clarity"])
    if "appetite" in pf or "satiety" in pf or "fibre" in cat or "fiber" in cat:
        benefits.append("appetite control support")
    if "focus" in pf:
        benefits.append("mental clarity")
    if "training" in pf or "performance" in cat:
        benefits.append("fasted training support")
    if not benefits:
        benefits.append("fasting adherence")
    return list(dict.fromkeys(benefits))


def evidence_grade_for_category(category: str) -> str:
    cat = (category or "").lower()
    for key, grade in (
        ("electrolyte", "B"),
        ("stimulant", "B"),
        ("fibre", "C"),
        ("fiber", "C"),
        ("ketone", "D"),
    ):
        if key in cat:
            return grade
    return "C"


def safety_status_for_ingredient(ingredient_id: str) -> str:
    if ingredient_id in ("caffeine", "green_tea_extract", "matcha", "chromium"):
        return "caution"
    if ingredient_id in ("glucomannan", "psyllium_husk"):
        return "caution"
    return "acceptable"


def compliance_permitted(ingredient_id: str) -> bool:
    return ingredient_id not in {
        "cinnamon",
        "chromium",
        "apple_cider_vinegar_powder",
        "moringa",
    }


def feasibility_status_for_ingredient(ingredient_id: str) -> str:
    if ingredient_id in ("psyllium_husk", "glucomannan", "bhb_ketones"):
        return "challenging"
    return "feasible"


def fasting_relevance_score(candidate: dict[str, Any]) -> float:
    benefits = candidate.get("mapped_benefits", [])
    if any(b in benefits for b in ("hydration", "clean energy", "mental clarity")):
        return 78.0
    return 65.0


def fasting_fit_score(candidate: dict[str, Any]) -> float:
    cat = (candidate.get("category") or "").lower()
    iid = candidate.get("ingredient_id", "")
    if "electrolyte" in cat or "amino acid" in cat:
        return 82.0
    if iid in ("glucomannan", "inulin", "psyllium_husk", "bhb_ketones"):
        return 48.0
    if "stimulant" in cat or iid == "caffeine":
        return 68.0
    return 62.0
