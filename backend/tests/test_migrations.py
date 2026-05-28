from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

PHASE2_TABLES = (
    "ingredient_scores",
    "formula_versions",
    "ingredient_dossiers",
    "research_reports",
)


def test_fresh_db_alembic_upgrade(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db_path = tmp_path / "fresh.db"
    url = f"sqlite:///{db_path}"
    backend = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url)

    command.upgrade(cfg, "001")
    engine = create_engine(url)
    tables_001 = set(inspect(engine).get_table_names())
    assert "research_runs" in tables_001
    for table in PHASE2_TABLES:
        assert table not in tables_001

    run_cols_001 = {c["name"] for c in inspect(engine).get_columns("research_runs")}
    assert "pipeline_version" not in run_cols_001

    command.upgrade(cfg, "head")
    tables = set(inspect(engine).get_table_names())
    assert "ingredients" in tables
    assert "research_runs" in tables
    assert "agent_outputs" in tables
    for table in PHASE2_TABLES:
        assert table in tables

    run_cols = {c["name"] for c in inspect(engine).get_columns("research_runs")}
    assert "pipeline_version" in run_cols

    with engine.connect() as conn:
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    assert rev == "002"


def test_no_create_all_on_startup():
    backend = Path(__file__).resolve().parents[1]
    for rel in ("app/main.py", "app/db/session.py"):
        text = (backend / rel).read_text(encoding="utf-8")
        assert "create_all" not in text, f"{rel} must not call Base.metadata.create_all()"
