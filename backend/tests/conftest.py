from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.context import RunContext
from app.core.config import Settings
from app.db import models  # noqa: F401
from app.scoring.weights import CANONICAL_WEIGHTS


def _alembic_upgrade(database_url: str) -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")


@pytest.fixture
def sample_context():
    seeds = [
        {
            "id": "sodium_chloride",
            "name": "Sodium chloride",
            "category": "electrolyte",
            "proposed_function": "hydration",
            "notes": "Test",
        },
        {
            "id": "cinnamon",
            "name": "Cinnamon",
            "category": "botanical",
            "proposed_function": "metabolic wellness",
            "notes": "Claim risk",
        },
    ]
    brief = {
        "target_benefits": ["Hydration"],
        "constraints": ["Low calorie"],
        "claims_to_avoid": ["Treats diabetes"],
        "market": "Australia",
    }
    config = {
        "scoring": {"canonical": True, "weights": dict(CANONICAL_WEIGHTS)},
        "compliance": {
            "safer_language": ["Supports hydration during fasting"],
            "disclaimer": "Not legal advice.",
        },
        "retrieval_mode": "mock",
        "retrieval_timeout_seconds": 15.0,
    }
    return RunContext(run_id="test-run", brief=brief, seeds=seeds, config=config)


@pytest.fixture
def test_settings(tmp_path, monkeypatch):
    import app.core.config as config_mod
    import app.db.session as db_session_mod

    monkeypatch.delenv("DATABASE_URL", raising=False)

    docs = tmp_path / "docs"
    (docs / "product").mkdir(parents=True)
    (docs / "data").mkdir(parents=True)
    (docs / "scoring").mkdir(parents=True)
    (docs / "compliance").mkdir(parents=True)

    (docs / "product" / "fasting_drink_product_brief.md").write_text(
        """# Fasting Drink Product Brief
Product:
- Test drink
Target benefits:
- Hydration
- Mental clarity
Product constraints:
- Low calorie
Claims to avoid:
- Treats diabetes
Market:
- Australia
""",
        encoding="utf-8",
    )
    (docs / "data" / "seed_ingredients.csv").write_text(
        "ingredient,category,proposed_function,notes\n"
        "Sodium chloride,electrolyte,hydration,Test seed\n",
        encoding="utf-8",
    )
    (docs / "scoring" / "ingredient_scoring_rubric.md").write_text(
        """# Ingredient Scoring Rubric
Total score out of 100.
## Weights
- Human evidence strength: 25%
- Fasting relevance: 20%
- Fasting-fit / does-not-break-fast suitability: 15%
- Safety: 15%
- Australian compliance and claim safety: 10%
- Formulation feasibility: 10%
- Consumer demand: 5%
""",
        encoding="utf-8",
    )
    (docs / "compliance" / "australia_claim_guardrails.md").write_text(
        "# Australian Compliance Guardrails\n## Avoid disease claims\n- Treats diabetes\n",
        encoding="utf-8",
    )

    db_path = tmp_path / "test.db"
    database_url = f"sqlite:///{db_path}"
    settings = Settings(
        database_url=database_url,
        project_root=tmp_path,
        agent_mode="mock",
        pipeline_version="phase1",
        enable_pilot_upload=False,
        retrieval_mode="mock",
    )

    config_mod.get_settings.cache_clear()
    monkeypatch.setattr(config_mod, "get_settings", lambda: settings)

    _alembic_upgrade(database_url)
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    monkeypatch.setattr(db_session_mod, "engine", engine)
    monkeypatch.setattr(db_session_mod, "SessionLocal", Session)
    return settings, Session


@pytest.fixture
def db_session(test_settings):
    _, Session = test_settings
    session = Session()
    try:
        yield session
    finally:
        session.close()
