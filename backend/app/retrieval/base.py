"""Retrieval adapter base protocol."""

from abc import ABC, abstractmethod

from app.retrieval.schemas import EvidenceSource


class BaseRetriever(ABC):
    """Adapter that returns normalized EvidenceSource records for an ingredient query."""

    source_type: str

    @abstractmethod
    def retrieve(self, ingredient_query: str, *, limit: int = 10) -> list[EvidenceSource]:
        """Fetch and normalize sources. Implementations must respect retrieval mode externally."""

    def build_search_query(self, ingredient_query: str) -> str:
        """Default query builder — subclasses may extend."""
        return f"{ingredient_query.strip()} fasting hydration"
