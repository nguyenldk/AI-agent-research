"""Ingredient dossier Markdown export (mock/demo)."""

from typing import Any

MOCK_NOTICE = (
    "> **Mock/demo output.** Citations are illustrative only. "
    "No live literature or regulatory retrieval was performed.\n"
)

TOP_DOSSIER_COUNT = 5


def _lookup_map(items: list[dict], key: str = "ingredient_id") -> dict[str, dict]:
    return {p[key]: p for p in items if key in p}


def _candidate_map(context) -> dict[str, dict]:  # noqa: ANN001
    return {c["ingredient_id"]: c for c in context.candidates()}


def build_ingredient_dossier(context, ingredient_id: str) -> str:  # noqa: ANN001
    """Render one dossier following docs/reports/ingredient_dossier_template.md."""
    cand = _candidate_map(context).get(ingredient_id, {})
    name = cand.get("name", ingredient_id)
    category = cand.get("category", "—")
    proposed = cand.get("proposed_function", "—")
    notes = cand.get("notes", "")

    ev = _lookup_map((context.evidence or {}).get("evidence_profiles", [])).get(ingredient_id, {})
    sa = _lookup_map((context.safety or {}).get("safety_profiles", [])).get(ingredient_id, {})
    co = _lookup_map(
        (context.compliance or {})
        .get("compliance_assessment", {})
        .get("ingredient_compliance", [])
    ).get(ingredient_id, {})
    fe = _lookup_map((context.feasibility or {}).get("feasibility_profiles", [])).get(
        ingredient_id, {}
    )

    ranked_item = next(
        (
            r
            for r in (context.ranking or {}).get("ranked_ingredients", [])
            if r.get("ingredient_id") == ingredient_id
        ),
        None,
    )
    rank_line = "Not in top shortlist"
    scores_block = "—"
    recommendation = "—"
    if ranked_item:
        rank_line = f"#{ranked_item.get('rank', '—')} (composite {ranked_item.get('composite_score', '—')}/100)"
        dims = ranked_item.get("dimension_scores", {})
        scores_block = "\n".join(f"- {k}: {v}" for k, v in dims.items()) or "—"
        recommendation = ranked_item.get("recommendation", "—")

    grade = ev.get("overall_grade", "—")
    ev_summary = "—"
    if ev.get("benefit_assessments"):
        ev_summary = ev["benefit_assessments"][0].get("summary", "—")

    safer_list = context.config.get("compliance", {}).get("safer_language", [])
    safer = ", ".join(safer_list[:3]) or "—"
    avoid = ", ".join((context.brief or {}).get("claims_to_avoid", [])[:3]) or "—"
    consumer = "Not available (Consumer Insight not run in Phase 2 pipeline)."
    if getattr(context, "consumer", None):
        profiles = context.consumer.get("insight_profiles", [])
        cp = _lookup_map(profiles).get(ingredient_id, {})
        if cp:
            consumer = cp.get("summary", consumer)

    lines = [
        f"# Ingredient Dossier: {name}",
        "",
        MOCK_NOTICE,
        "",
        "## Ingredient",
        name,
        "",
        "## Category",
        category,
        "",
        "## Proposed Function",
        proposed,
        "",
        "## Fasting Use Case",
        f"[MOCK] Supports fasting-window goals: {', '.join(cand.get('mapped_benefits', [])[:3]) or 'hydration / focus'}.",
        "",
        "## Mechanism of Action",
        f"[MOCK] {notes or 'Mechanism summary pending specialist review.'}",
        "",
        "## Human Evidence Summary",
        ev_summary,
        "",
        "## Evidence Grade",
        grade,
        "",
        "## Effective Dose Range",
        f"[MOCK] {fe.get('solubility_notes', 'Refer to formulation feasibility profile.')}",
        "",
        "## Fasting Compatibility",
        f"[MOCK] Fasting-fit score context from discovery notes: {cand.get('fasting_fit_notes', 'compatible when unsweetened')}.",
        "",
        "## Safety Review",
        f"Status: {sa.get('safety_status', '—')}. {sa.get('rationale', '[MOCK] Safety screening only.')}",
        "",
        "## Australian Claim Risk",
        f"Permitted in food: {co.get('permitted_in_food', '—')}. {co.get('max_level_notes', '')}",
        "",
        "## Safer Claim Language",
        safer,
        "",
        "## Claims to Avoid",
        avoid,
        "",
        "## Formulation Feasibility",
        f"{fe.get('feasibility_status', '—')}: {fe.get('notes', '[MOCK] Powder drink feasibility.')}",
        "",
        "## Consumer Insight Summary",
        consumer,
        "",
        "## Scores",
        f"Rank: {rank_line}",
        scores_block,
        "",
        "## Final Recommendation",
        recommendation,
        "",
        "## Citations",
        "[MOCK/DEMO] See run citations table; no external bibliographic retrieval.",
        "",
    ]
    return "\n".join(lines)


def build_top_dossiers(context, limit: int = TOP_DOSSIER_COUNT) -> list[dict[str, Any]]:  # noqa: ANN001
    ranked = (context.ranking or {}).get("ranked_ingredients", [])[:limit]
    out = []
    for item in ranked:
        iid = item["ingredient_id"]
        out.append(
            {
                "ingredient_id": iid,
                "name": item.get("name", iid),
                "rank": item.get("rank"),
                "markdown": build_ingredient_dossier(context, iid),
            }
        )
    return out
