"""Legacy shim — prefer app.agents.registry.get_agent()."""

from typing import Any

from app.agents.context import RunContext


def run_agent(agent_name: str, ctx: dict[str, Any]) -> dict[str, Any]:
    from app.agents.registry import CONTEXT_KEYS, get_agent

    run_ctx = RunContext(
        run_id=ctx["run_id"],
        brief=ctx["brief"],
        seeds=ctx["seeds"],
        config=ctx.get("config", {}),
        discovery=ctx.get("discovery"),
        evidence=ctx.get("evidence"),
        safety=ctx.get("safety"),
        compliance=ctx.get("compliance"),
        feasibility=ctx.get("feasibility"),
        ranking=ctx.get("ranking"),
        formula=ctx.get("formula"),
    )
    output = get_agent(agent_name).run(run_ctx)
    key = CONTEXT_KEYS.get(agent_name)
    if key:
        setattr(run_ctx, key, output)
    return output
