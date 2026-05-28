"""Shared execution context passed between agents."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RunContext:
    run_id: str
    brief: dict[str, Any]
    seeds: list[dict[str, Any]]
    config: dict[str, Any] = field(default_factory=dict)
    discovery: dict[str, Any] | None = None
    evidence: dict[str, Any] | None = None
    safety: dict[str, Any] | None = None
    compliance: dict[str, Any] | None = None
    feasibility: dict[str, Any] | None = None
    ranking: dict[str, Any] | None = None
    formula: dict[str, Any] | None = None
    consumer: dict[str, Any] | None = None
    report: dict[str, Any] | None = None

    def candidates(self) -> list[dict[str, Any]]:
        if not self.discovery:
            return []
        return self.discovery.get("candidates", [])
