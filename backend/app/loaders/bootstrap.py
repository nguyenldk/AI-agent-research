"""Bootstrap database with brief, seeds, and config snapshots."""

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import Ingredient, ProductBrief
from app.loaders.brief import load_product_brief
from app.loaders.compliance import load_compliance_rules
from app.loaders.scoring import load_scoring_config
from app.loaders.seeds import load_seed_ingredients


def ensure_product_brief(db: Session, settings: Settings) -> ProductBrief:
    data = load_product_brief(settings.product_brief_path)
    existing = (
        db.query(ProductBrief)
        .filter(ProductBrief.content_hash == data["content_hash"])
        .first()
    )
    if existing:
        return existing
    brief = ProductBrief(
        version="1.0.0",
        content_json=data,
        source_path=data.get("source_path"),
        content_hash=data["content_hash"],
    )
    db.add(brief)
    db.commit()
    db.refresh(brief)
    return brief


def ensure_seed_ingredients(db: Session, settings: Settings) -> list[Ingredient]:
    seeds = load_seed_ingredients(settings.seed_ingredients_path)
    out: list[Ingredient] = []
    for s in seeds:
        ing = db.get(Ingredient, s["id"])
        if ing is None:
            ing = Ingredient(
                id=s["id"],
                name=s["name"],
                category=s.get("category"),
                proposed_function=s.get("proposed_function"),
                notes=s.get("notes"),
            )
            db.add(ing)
        else:
            ing.name = s["name"]
            ing.category = s.get("category")
            ing.proposed_function = s.get("proposed_function")
            ing.notes = s.get("notes")
        out.append(ing)
    db.commit()
    for ing in out:
        db.refresh(ing)
    return out


def load_runtime_config(settings: Settings) -> dict:
    return {
        "scoring": load_scoring_config(settings.scoring_rubric_path),
        "compliance": load_compliance_rules(settings.compliance_guardrails_path),
        "agent_mode": settings.agent_mode,
        "retrieval_mode": settings.retrieval_mode,
        "retrieval_timeout_seconds": settings.retrieval_timeout_seconds,
    }
