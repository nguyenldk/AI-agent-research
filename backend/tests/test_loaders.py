from app.core.config import Settings
from app.loaders.brief import load_product_brief
from app.loaders.compliance import load_compliance_rules
from app.loaders.scoring import load_scoring_config
from app.loaders.seeds import load_seed_ingredients


def test_load_real_docs_if_present():
    settings = Settings()
    if not settings.product_brief_path.exists():
        return
    brief = load_product_brief(settings.product_brief_path)
    assert "Hydration" in brief["target_benefits"] or len(brief["target_benefits"]) > 0

    seeds = load_seed_ingredients(settings.seed_ingredients_path)
    assert len(seeds) >= 20

    scoring = load_scoring_config(settings.scoring_rubric_path)
    assert scoring["weights"]["evidence"] == 0.25

    rules = load_compliance_rules(settings.compliance_guardrails_path)
    assert rules["require_professional_review"] is True
