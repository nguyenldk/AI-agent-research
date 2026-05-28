"""Initial schema — Phase 0–1 + pilot tables

Revision ID: 001
Revises:
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "product_briefs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("version", sa.String(32)),
        sa.Column("content_json", sa.JSON(), nullable=False),
        sa.Column("source_path", sa.String(512)),
        sa.Column("content_hash", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "research_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("brief_id", sa.String(36), sa.ForeignKey("product_briefs.id"), nullable=False),
        sa.Column("status", sa.String(32)),
        sa.Column("agent_mode", sa.String(16)),
        sa.Column("error_message", sa.Text()),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "ingredients",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(64)),
        sa.Column("proposed_function", sa.String(255)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "run_ingredients",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("ingredient_id", sa.String(128), sa.ForeignKey("ingredients.id"), nullable=False),
        sa.Column("source", sa.String(32)),
        sa.Column("status", sa.String(32)),
        sa.UniqueConstraint("run_id", "ingredient_id", name="uq_run_ingredient"),
    )
    op.create_table(
        "agent_executions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("agent_name", sa.String(64), nullable=False),
        sa.Column("agent_version", sa.String(16)),
        sa.Column("status", sa.String(32)),
        sa.Column("confidence_score", sa.Float()),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "agent_outputs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("execution_id", sa.String(36), sa.ForeignKey("agent_executions.id"), nullable=False, unique=True),
        sa.Column("output_json", sa.JSON(), nullable=False),
        sa.Column("schema_version", sa.String(16)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "agent_errors",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("execution_id", sa.String(36), sa.ForeignKey("agent_executions.id"), nullable=False),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("recoverable", sa.Boolean()),
        sa.Column("context", sa.JSON()),
    )
    op.create_table(
        "citations",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("url", sa.String(1024)),
        sa.Column("accessed_at", sa.String(32)),
        sa.Column("excerpt", sa.Text()),
        sa.Column("source_agent", sa.String(64)),
        sa.Column("is_mock", sa.Boolean(), default=False),
    )
    op.create_table(
        "pilot_participants",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("research_runs.id")),
        sa.Column("participant_id", sa.String(64), nullable=False),
        sa.Column("formula_version", sa.String(32), nullable=False),
        sa.Column("date", sa.Date()),
        sa.Column("time_since_last_meal", sa.Integer()),
        sa.Column("hunger_score", sa.Integer()),
        sa.Column("energy_score", sa.Integer()),
        sa.Column("mental_clarity_score", sa.Integer()),
        sa.Column("cravings_score", sa.Integer()),
        sa.Column("taste_score", sa.Integer()),
        sa.Column("aftertaste_score", sa.Integer()),
        sa.Column("gi_symptoms", sa.String(128)),
        sa.Column("fasting_completed", sa.String(16)),
        sa.Column("repeat_use_intent", sa.Integer()),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("pilot_participants")
    op.drop_table("citations")
    op.drop_table("agent_errors")
    op.drop_table("agent_outputs")
    op.drop_table("agent_executions")
    op.drop_table("run_ingredients")
    op.drop_table("ingredients")
    op.drop_table("research_runs")
    op.drop_table("product_briefs")
