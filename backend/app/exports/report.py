"""Research report Markdown export (mock/demo)."""

MOCK_HEADER = "[MOCK/DEMO] "


def build_research_report_markdown(context) -> str:  # noqa: ANN001
    brief = context.brief or {}
    ranking = context.ranking or {}
    ranked = ranking.get("ranked_ingredients", [])
    excluded = ranking.get("excluded_ingredients", [])
    formulas = (context.formula or {}).get("formulas", [])
    primary_formula = formulas[0] if formulas else None

    product = brief.get("product", "Fasting-compatible powder drink")
    benefits = ", ".join(brief.get("target_benefits", [])) or "—"
    constraints = ", ".join(brief.get("constraints", [])) or "—"
    claims_avoid = brief.get("claims_to_avoid", [])
    safer = context.config.get("compliance", {}).get("safer_language", [])

    safety_flags = []
    for p in (context.safety or {}).get("safety_profiles", []):
        if p.get("safety_status") in ("caution", "reject"):
            safety_flags.append(f"- **{p['ingredient_id']}**: {p.get('safety_status')} — {p.get('summary', '')[:120]}")

    compliance_flags = []
    co_list = (context.compliance or {}).get("compliance_assessment", {}).get(
        "ingredient_compliance", []
    )
    for p in co_list:
        if not p.get("permitted_in_food", True):
            compliance_flags.append(
                f"- **{p['ingredient_id']}**: not permitted in food — {p.get('max_level_notes', '')}"
            )

    top_lines = []
    for r in ranked[:8]:
        top_lines.append(
            f"| {r.get('rank', '—')} | {r.get('name', r['ingredient_id'])} | "
            f"{r.get('composite_score', '—')} | {r.get('recommendation', '—')} |"
        )

    excl_lines = [
        f"- **{e['ingredient_id']}** ({e.get('primary_exclusion_reason', '—')}): {e.get('notes', '')}"
        for e in excluded[:12]
    ]

    formula_section = "No formula concepts generated."
    if primary_formula:
        ing_lines = ", ".join(
            f"{i['name']} ({i['mg_per_serve']} mg)" for i in primary_formula.get("ingredients", [])[:6]
        )
        formula_section = (
            f"**{primary_formula.get('variant_name', 'Variant')}** (`{primary_formula.get('formula_id', '')}`)\n\n"
            f"- Target use: {primary_formula.get('target_use', '—')}\n"
            f"- Ingredients: {ing_lines}\n"
            f"- Mixing: {primary_formula.get('mixing_instructions', '—')}\n"
            f"- Rationale: {primary_formula.get('rationale', '')}"
        )

    claim_suggestions = "\n".join(f"- {c}" for c in (primary_formula or {}).get("suggested_claims", safer[:5]))
    if claims_avoid:
        avoid_block = (
            f"{len(claims_avoid)} prohibited claim categories are recorded in the product brief "
            "(see `docs/compliance/australia_claim_guardrails.md`). "
            "Do not use disease, therapeutic, detox, or unqualified outcome promises in customer-facing copy."
        )
    else:
        avoid_block = "—"

    limitations = [
        "Mock/demo mode — no live LLM, PubMed, ClinicalTrials.gov, FSANZ/TGA, or consumer scraping.",
        "Evidence grades are heuristic placeholders from seed categories.",
        "Compliance output is automated risk screening only.",
        "Consumer insight not included in Phase 2 default pipeline.",
    ]

    experiments = [
        "Blind taste panel vs. electrolyte baseline (n≥20).",
        "Hunger/energy VAS during 16:8 fast (pilot n≥15).",
        "Solubility and sedimentation at 4°C and 22°C.",
        "Stability screen for magnesium + citric acid matrix.",
    ]

    disclaimers = [
        "**Not medical, legal, or regulatory advice.**",
        "Professional FSANZ/TGA/legal review required before any market claims.",
        "All citations in this run are mock/demo unless explicitly verified externally.",
    ]

    md = f"""# {MOCK_HEADER}Fasting Drink Research Report

## Executive Summary

[MOCK/DEMO] Internal research run `{context.run_id}` evaluated seed and discovered ingredients for **{product}** 
(Australia-first). **{len(ranked)}** ingredients ranked for inclusion; **{len(excluded)}** excluded. 
**{len(formulas)}** formula concept(s) proposed. This document is for internal R&D planning only.

## Product Goal

- **Product:** {product}
- **Target benefits:** {benefits}
- **Constraints:** {constraints}
- **Market:** {brief.get('market', 'Australia')}

## Top Ranked Ingredients

| Rank | Ingredient | Score | Recommendation |
|------|------------|-------|----------------|
{chr(10).join(top_lines) if top_lines else '| — | — | — | — |'}

## Excluded Ingredients and Reasons

{chr(10).join(excl_lines) if excl_lines else '—'}

## Safety Concerns

{chr(10).join(safety_flags) if safety_flags else 'No elevated mock safety flags in shortlist.'}

## Compliance Concerns

{chr(10).join(compliance_flags) if compliance_flags else 'No high-risk mock compliance flags in shortlist.'}

## Formula Concept

{formula_section}

## Claim Wording Suggestions

{claim_suggestions or '—'}

## Claims to Avoid

{avoid_block}

## Limitations

{chr(10).join(f'- {x}' for x in limitations)}

## Next Recommended Experiments

{chr(10).join(f'- {x}' for x in experiments)}

## Disclaimer

{chr(10).join(disclaimers)}
"""
    return md
