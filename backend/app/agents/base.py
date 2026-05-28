"""Agent base protocol and retrieval interfaces (stubs for later phases)."""

from abc import ABC, abstractmethod
from typing import Any, Protocol, Type

from pydantic import BaseModel

from app.agents.constants import AGENT_VERSION
from app.agents.context import RunContext


class LiteratureRetrieval(Protocol):
    """Future: PubMed, etc."""

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]: ...


class RegulatoryRetrieval(Protocol):
    """Future: FSANZ / TGA corpora."""

    def lookup_ingredient(self, name: str) -> dict[str, Any] | None: ...


class ConsumerRetrieval(Protocol):
    """Future: reviews, forums."""

    def summarize_market(self, topic: str) -> dict[str, Any]: ...


class BaseAgent(ABC):
    name: str
    version: str = AGENT_VERSION
    output_model: Type[BaseModel]

    def run(self, context: RunContext) -> dict[str, Any]:
        """Execute agent and return validated structured JSON."""
        raw = self.execute(context)
        validated = self.output_model.model_validate(raw)
        return validated.model_dump(mode="json")

    @abstractmethod
    def execute(self, context: RunContext) -> dict[str, Any]:
        """Produce raw output dict before schema validation."""
