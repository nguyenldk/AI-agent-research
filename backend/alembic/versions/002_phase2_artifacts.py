"""Phase 2 artifacts — scores, formulas, dossiers, reports

Revision ID: 002
Revises: 001
Create Date: 2026-05-22

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "research_runs",
        sa.Column("pipeline_version", sa.String(16), server_default="phase1", nullable=False),
    )

    op.create_table(
        "ingredient_scores",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("ingredient_id", sa.String(128), nullable=False),
        sa.Column("rank", sa.Integer()),
        sa.Column("total_score", sa.Float()),
        sa.Column("recommendation", sa.String(32)),
        sa.Column("dimension_scores", sa.JSON()),
        sa.Column("is_mock", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_ingredient_scores_run_id", "ingredient_scores", ["run_id"])
    op.create_index("ix_ingredient_scores_ingredient_id", "ingredient_scores", ["ingredient_id"])

    op.create_table(
        "formula_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("formula_id", sa.String(64), nullable=False),
        sa.Column("variant_name", sa.String(128)),
        sa.Column("formula_json", sa.JSON(), nullable=False),
        sa.Column("is_mock", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_formula_versions_run_id", "formula_versions", ["run_id"])

    op.create_table(
        "ingredient_dossiers",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("ingredient_id", sa.String(128), nullable=False),
        sa.Column("markdown", sa.Text(), nullable=False),
        sa.Column("is_mock", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("run_id", "ingredient_id", name="uq_run_dossier"),
    )
    op.create_index("ix_ingredient_dossiers_run_id", "ingredient_dossiers", ["run_id"])

    op.create_table(
        "research_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False, unique=True),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("markdown", sa.Text(), nullable=False),
        sa.Column("report_json", sa.JSON()),
        sa.Column("is_mock", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("research_reports")
    op.drop_table("ingredient_dossiers")
    op.drop_table("formula_versions")
    op.drop_table("ingredient_scores")
    op.drop_column("research_runs", "pipeline_version")
