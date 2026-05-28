"""Research run orchestrator — Phase 0–1 default pipeline."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session, joinedload

from app.agents.constants import AGENT_FORMULA, AGENT_REPORT, AGENT_VERSION
from app.agents.context import RunContext
from app.agents.registry import CONTEXT_KEYS, get_agent, get_pipeline_for_version
from app.core.config import Settings, get_settings
from app.db.models import (
    AgentError,
    AgentExecution,
    AgentOutput,
    Citation,
    ResearchRun,
    RunIngredient,
)
from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients, load_runtime_config
from app.services.phase2_persistence import persist_phase2_artifacts


def _ensure_mock_mode(settings: Settings) -> None:
    settings.validate_runtime()


def _persist_citations(db: Session, run_id: str, citations: list[dict]) -> None:
    for c in citations:
        cid = c.get("id")
        if not cid:
            continue
        if db.get(Citation, cid):
            continue
        db.add(
            Citation(
                id=cid,
                run_id=run_id,
                type=c.get("type", "mock"),
                title=c.get("title", ""),
                url=c.get("url"),
                accessed_at=c.get("accessed_at"),
                excerpt=c.get("excerpt"),
                source_agent=c.get("source_agent"),
                is_mock=bool(c.get("is_mock", c.get("type") == "mock")),
            )
        )


def _start_execution(db: Session, run_id: str, agent_name: str) -> AgentExecution:
    ex = AgentExecution(
        run_id=run_id,
        agent_name=agent_name,
        agent_version=AGENT_VERSION,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(ex)
    db.commit()
    db.refresh(ex)
    return ex


def _complete_execution(
    db: Session,
    execution: AgentExecution,
    output: dict[str, Any],
) -> None:
    execution.status = "completed"
    execution.completed_at = datetime.now(timezone.utc)
    execution.confidence_score = output.get("confidence_score")
    db.add(
        AgentOutput(
            execution_id=execution.id,
            output_json=output,
            schema_version="1.0.0",
        )
    )
    for err in output.get("errors") or []:
        db.add(
            AgentError(
                execution_id=execution.id,
                code=err.get("code", "UNKNOWN"),
                message=err.get("message", ""),
                recoverable=err.get("recoverable", True),
                context=err.get("context"),
            )
        )
    _persist_citations(db, execution.run_id, output.get("citations", []))
    db.commit()


def _fail_run(db: Session, run: ResearchRun, message: str) -> None:
    run.status = "failed"
    run.error_message = message
    run.completed_at = datetime.now(timezone.utc)
    db.commit()


def _fail_execution(db: Session, execution: AgentExecution, message: str) -> None:
    execution.status = "failed"
    execution.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.add(
        AgentError(
            execution_id=execution.id,
            code="AGENT_FAILED",
            message=message,
            recoverable=False,
        )
    )
    db.commit()


class Orchestrator:
    def __init__(self, db: Session, settings: Settings | None = None):
        self.db = db
        self.settings = settings or get_settings()

    def create_run(self) -> ResearchRun:
        _ensure_mock_mode(self.settings)
        brief = ensure_product_brief(self.db, self.settings)
        seeds = ensure_seed_ingredients(self.db, self.settings)

        run = ResearchRun(
            brief_id=brief.id,
            status="pending",
            agent_mode=self.settings.agent_mode,
            pipeline_version=self.settings.pipeline_version,
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)

        for ing in seeds:
            self.db.add(
                RunIngredient(
                    run_id=run.id,
                    ingredient_id=ing.id,
                    source="seed",
                    status="candidate",
                )
            )
        self.db.commit()
        return run

    def execute_pipeline(self, run_id: str, pipeline_version: str | None = None) -> ResearchRun:
        _ensure_mock_mode(self.settings)
        version = pipeline_version or self.settings.pipeline_version
        pipeline = get_pipeline_for_version(version)

        run = (
            self.db.query(ResearchRun)
            .options(
                joinedload(ResearchRun.brief),
                joinedload(ResearchRun.run_ingredients).joinedload(RunIngredient.ingredient),
            )
            .filter(ResearchRun.id == run_id)
            .first()
        )
        if not run:
            raise ValueError(f"Run not found: {run_id}")

        seed_rows = [
            {
                "id": ri.ingredient_id,
                "name": ri.ingredient.name,
                "category": ri.ingredient.category,
                "proposed_function": ri.ingredient.proposed_function,
                "notes": ri.ingredient.notes,
            }
            for ri in run.run_ingredients
        ]

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        self.db.commit()

        ctx = RunContext(
            run_id=run_id,
            brief=run.brief.content_json,
            seeds=seed_rows,
            config=load_runtime_config(self.settings),
        )

        try:
            for agent_name in pipeline:
                agent = get_agent(agent_name)
                execution = _start_execution(self.db, run_id, agent_name)
                try:
                    output = agent.run(ctx)
                except Exception as e:
                    _fail_execution(self.db, execution, str(e))
                    _fail_run(self.db, run, f"{agent_name} failed: {e}")
                    raise

                _complete_execution(self.db, execution, output)
                key = CONTEXT_KEYS[agent_name]
                setattr(ctx, key, output)

            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.pipeline_version = version
            self.db.commit()

            if version == "phase2":
                persist_phase2_artifacts(self.db, run_id, ctx)

            self.db.refresh(run)
            return run
        except Exception:
            if run.status == "running":
                _fail_run(self.db, run, run.error_message or "Pipeline failed")
            raise

    def execute_mock_pipeline(self, run_id: str) -> ResearchRun:
        """Alias for execute_pipeline while AGENT_MODE=mock."""
        return self.execute_pipeline(run_id)

    def get_agent_output(self, run_id: str, agent_name: str) -> dict[str, Any] | None:
        run = self.db.get(ResearchRun, run_id)
        if not run:
            raise ValueError(f"Run not found: {run_id}")
        for ex in run.executions:
            if ex.agent_name == agent_name and ex.output:
                return ex.output.output_json
        return None

    def get_run_summary(self, run_id: str) -> dict[str, Any]:
        run = (
            self.db.query(ResearchRun)
            .options(joinedload(ResearchRun.executions).joinedload(AgentExecution.output))
            .filter(ResearchRun.id == run_id)
            .first()
        )
        if not run:
            raise ValueError(f"Run not found: {run_id}")

        executions = []
        for ex in sorted(run.executions, key=lambda e: e.started_at or e.created_at):
            out = ex.output.output_json if ex.output else None
            executions.append(
                {
                    "agent_name": ex.agent_name,
                    "status": ex.status,
                    "confidence_score": ex.confidence_score,
                    "output_preview": _preview_output(ex.agent_name, out),
                }
            )

        ranking_output = self.get_agent_output(run_id, "ingredient_ranking_judge")
        formula_output = self.get_agent_output(run_id, AGENT_FORMULA)

        return {
            "run_id": run.id,
            "status": run.status,
            "agent_mode": run.agent_mode,
            "pipeline_version": run.pipeline_version or self.settings.pipeline_version,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "executions": executions,
            "top_ranked": (ranking_output or {}).get("ranked_ingredients", [])[:5],
            "formulas": (formula_output or {}).get("formulas", []),
            "config": load_runtime_config(self.settings),
        }


def _preview_output(agent_name: str, output: dict | None) -> Any:
    if not output:
        return None
    if agent_name == "ingredient_discovery":
        return {"candidate_count": len(output.get("candidates", []))}
    if agent_name == "ingredient_ranking_judge":
        return {
            "ranked_count": len(output.get("ranked_ingredients", [])),
            "excluded_count": len(output.get("excluded_ingredients", [])),
        }
    if agent_name == "formula_builder":
        return {"formula_count": len(output.get("formulas", []))}
    if agent_name == "scientific_evidence":
        return {"profile_count": len(output.get("evidence_profiles", []))}
    if agent_name == "safety":
        return {"profile_count": len(output.get("safety_profiles", []))}
    if agent_name == "australian_compliance":
        return {
            "ingredient_count": len(
                output.get("compliance_assessment", {}).get("ingredient_compliance", [])
            )
        }
    if agent_name == "formulation_feasibility":
        return {
            "profile_count": len(output.get("feasibility_profiles", [])),
            "overall": output.get("aggregate_assessment", {}).get("overall_feasibility"),
        }
    if agent_name == AGENT_REPORT:
        report = output.get("report", {})
        return {
            "title": report.get("title"),
            "markdown_chars": len(report.get("markdown", "")),
            "dossier_count": len(output.get("dossiers", [])),
        }
    return {"keys": list(output.keys())[:8]}
