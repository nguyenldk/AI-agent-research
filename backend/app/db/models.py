"""SQLAlchemy models — Phase 0–1 core + pilot tables for Phase 4."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base

# SQLite-compatible JSON type
JsonType = JSON().with_variant(JSONB(), "postgresql")


def _uuid() -> str:
    return str(uuid.uuid4())


class ProductBrief(Base):
    __tablename__ = "product_briefs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    content_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False)
    source_path: Mapped[str | None] = mapped_column(String(512))
    content_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    runs: Mapped[list["ResearchRun"]] = relationship(back_populates="brief")


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    brief_id: Mapped[str] = mapped_column(ForeignKey("product_briefs.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending|running|completed|failed
    agent_mode: Mapped[str] = mapped_column(String(16), default="mock")
    pipeline_version: Mapped[str] = mapped_column(String(16), default="phase1")
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    brief: Mapped["ProductBrief"] = relationship(back_populates="runs")
    executions: Mapped[list["AgentExecution"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    run_ingredients: Mapped[list["RunIngredient"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    citations: Mapped[list["Citation"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    pilot_rows: Mapped[list["PilotParticipant"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    ingredient_scores: Mapped[list["IngredientScore"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    formula_versions: Mapped[list["FormulaVersion"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    dossiers: Mapped[list["IngredientDossier"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    research_report: Mapped["ResearchReport | None"] = relationship(
        back_populates="run", uselist=False, cascade="all, delete-orphan"
    )


class IngredientScore(Base):
    __tablename__ = "ingredient_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    rank: Mapped[int | None] = mapped_column(Integer)
    total_score: Mapped[float | None] = mapped_column(Float)
    recommendation: Mapped[str | None] = mapped_column(String(32))
    dimension_scores: Mapped[dict[str, Any] | None] = mapped_column(JsonType)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="ingredient_scores")


class FormulaVersion(Base):
    __tablename__ = "formula_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    formula_id: Mapped[str] = mapped_column(String(64), nullable=False)
    variant_name: Mapped[str | None] = mapped_column(String(128))
    formula_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="formula_versions")


class IngredientDossier(Base):
    __tablename__ = "ingredient_dossiers"
    __table_args__ = (UniqueConstraint("run_id", "ingredient_id", name="uq_run_dossier"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(String(128), nullable=False)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="dossiers")


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    report_json: Mapped[dict[str, Any] | None] = mapped_column(JsonType)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="research_report")


class Ingredient(Base):
    __tablename__ = "ingredients"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)  # slug
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    proposed_function: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run_links: Mapped[list["RunIngredient"]] = relationship(back_populates="ingredient")


class RunIngredient(Base):
    __tablename__ = "run_ingredients"
    __table_args__ = (UniqueConstraint("run_id", "ingredient_id", name="uq_run_ingredient"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="seed")  # seed|discovery
    status: Mapped[str] = mapped_column(String(32), default="candidate")

    run: Mapped["ResearchRun"] = relationship(back_populates="run_ingredients")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="run_links")


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    agent_version: Mapped[str] = mapped_column(String(16), default="1.0.0")
    status: Mapped[str] = mapped_column(String(32), default="pending")
    confidence_score: Mapped[float | None] = mapped_column(Float)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="executions")
    output: Mapped["AgentOutput | None"] = relationship(
        back_populates="execution", uselist=False, cascade="all, delete-orphan"
    )
    errors: Mapped[list["AgentError"]] = relationship(
        back_populates="execution", cascade="all, delete-orphan"
    )


class AgentOutput(Base):
    __tablename__ = "agent_outputs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    execution_id: Mapped[str] = mapped_column(
        ForeignKey("agent_executions.id"), nullable=False, unique=True
    )
    output_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), default="1.0.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    execution: Mapped["AgentExecution"] = relationship(back_populates="output")


class AgentError(Base):
    __tablename__ = "agent_errors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    execution_id: Mapped[str] = mapped_column(ForeignKey("agent_executions.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    recoverable: Mapped[bool] = mapped_column(Boolean, default=True)
    context: Mapped[dict[str, Any] | None] = mapped_column(JsonType)

    execution: Mapped["AgentExecution"] = relationship(back_populates="errors")


class Citation(Base):
    __tablename__ = "citations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. mock:disc:001
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # mock|literature|regulatory|...
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    url: Mapped[str | None] = mapped_column(String(1024))
    accessed_at: Mapped[str | None] = mapped_column(String(32))
    excerpt: Mapped[str | None] = mapped_column(Text)
    source_agent: Mapped[str | None] = mapped_column(String(64))
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)

    run: Mapped["ResearchRun"] = relationship(back_populates="citations")


class PilotParticipant(Base):
    """Phase 4 pilot data — table ready in Phase 0; upload in later phase."""

    __tablename__ = "pilot_participants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("research_runs.id"), index=True)
    participant_id: Mapped[str] = mapped_column(String(64), nullable=False)
    formula_version: Mapped[str] = mapped_column(String(32), nullable=False)
    date: Mapped[datetime | None] = mapped_column(Date)
    time_since_last_meal: Mapped[int | None] = mapped_column(Integer)
    hunger_score: Mapped[int | None] = mapped_column(Integer)
    energy_score: Mapped[int | None] = mapped_column(Integer)
    mental_clarity_score: Mapped[int | None] = mapped_column(Integer)
    cravings_score: Mapped[int | None] = mapped_column(Integer)
    taste_score: Mapped[int | None] = mapped_column(Integer)
    aftertaste_score: Mapped[int | None] = mapped_column(Integer)
    gi_symptoms: Mapped[str | None] = mapped_column(String(128))
    fasting_completed: Mapped[str | None] = mapped_column(String(16))
    repeat_use_intent: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped["ResearchRun | None"] = relationship(back_populates="pilot_rows")
