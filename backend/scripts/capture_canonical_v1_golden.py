"""One-shot capture of canonical_v1 golden ranked fixtures (Phase 11).

Run from backend/:
  python scripts/capture_canonical_v1_golden.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.constants import AGENT_RANKING
from app.core.config import Settings
from app.main import app
from app.scoring.weights import CANONICAL_WEIGHTS, SCORING_RUBRIC_VERSION
from tests.golden_canonical_v1 import FIXTURE_DIR, normalize_ranked_list

PROJECT_ROOT = BACKEND_DIR.parent


def _setup_db(database_url: str):
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    return engine, Session


def main() -> None:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    db_path = FIXTURE_DIR / "_capture_temp.db"
    if db_path.exists():
        db_path.unlink()
    database_url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(
        database_url=database_url,
        project_root=PROJECT_ROOT,
        agent_mode="mock",
        pipeline_version="phase1",
        retrieval_mode="mock",
        enable_pilot_upload=False,
    )

    import app.core.config as config_mod
    import app.db.session as db_session_mod

    config_mod.get_settings.cache_clear()
    config_mod.get_settings = lambda: settings  # type: ignore[method-assign]

    engine, Session = _setup_db(database_url)
    db_session_mod.engine = engine
    db_session_mod.SessionLocal = Session

    client = TestClient(app)

    # Phase 1
    p1 = client.post("/api/runs").json()
    ranking = client.get(f"/api/runs/{p1['run_id']}/agents/{AGENT_RANKING}").json()["output"]
    phase1_payload = {
        "scoring_rubric_version": SCORING_RUBRIC_VERSION,
        "weights_used": dict(CANONICAL_WEIGHTS),
        "ranked_ingredients": normalize_ranked_list(ranking.get("ranked_ingredients", [])),
        "ranked_ingredient_ids": [
            i["ingredient_id"] for i in ranking.get("ranked_ingredients", [])
        ],
    }

    # Phase 2
    p2 = client.post("/api/runs/phase2").json()
    ranked = client.get(f"/api/runs/{p2['run_id']}/ranked").json()
    phase2_payload = {
        "scoring_rubric_version": ranked.get("scoring_rubric_version"),
        "weights_used": ranked.get("weights_used"),
        "ranked_ingredients": normalize_ranked_list(ranked.get("ranked_ingredients", [])),
        "ranked_ingredient_ids": [
            i["ingredient_id"] for i in ranked.get("ranked_ingredients", [])
        ],
    }

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    (FIXTURE_DIR / "phase1_ranked.json").write_text(
        json.dumps(phase1_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (FIXTURE_DIR / "phase2_ranked.json").write_text(
        json.dumps(phase2_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    manifest = {
        "capture_script": "scripts/capture_canonical_v1_golden.py",
        "project_root": str(PROJECT_ROOT),
        "agent_mode": "mock",
        "retrieval_mode": "mock",
        "scoring_rubric_version": SCORING_RUBRIC_VERSION,
        "phase1_ranked_count": len(phase1_payload["ranked_ingredients"]),
        "phase2_ranked_count": len(phase2_payload["ranked_ingredients"]),
    }
    (FIXTURE_DIR / "_capture_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {FIXTURE_DIR / 'phase1_ranked.json'} ({manifest['phase1_ranked_count']} ranked)")
    print(f"Wrote {FIXTURE_DIR / 'phase2_ranked.json'} ({manifest['phase2_ranked_count']} ranked)")

    engine.dispose()
    if db_path.exists():
        db_path.unlink()


if __name__ == "__main__":
    main()
