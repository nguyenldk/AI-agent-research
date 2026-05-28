import pytest

from app.loaders.brief import LoaderError, load_product_brief
from app.loaders.compliance import load_compliance_rules
from app.loaders.scoring import load_scoring_config
from app.loaders.seeds import load_seed_ingredients


def test_brief_missing(tmp_path):
    with pytest.raises(LoaderError, match="not found"):
        load_product_brief(tmp_path / "x.md")


def test_brief_empty(tmp_path):
    p = tmp_path / "b.md"
    p.write_text("  ", encoding="utf-8")
    with pytest.raises(LoaderError, match="empty"):
        load_product_brief(p)


def test_seed_bad_columns(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("ingredient,notes\nx,n\n", encoding="utf-8")
    with pytest.raises(LoaderError, match="required columns"):
        load_seed_ingredients(p)


def test_compliance_empty(tmp_path):
    p = tmp_path / "c.md"
    p.write_text("# Australian Compliance Guardrails\n", encoding="utf-8")
    with pytest.raises(LoaderError, match="Avoid disease"):
        load_compliance_rules(p)


def test_scoring_bad_heading(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("# Other\n", encoding="utf-8")
    with pytest.raises(LoaderError, match="missing expected heading"):
        load_scoring_config(p)
