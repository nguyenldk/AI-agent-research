"""Mock evidence sources — always labeled demo, never live bibliographic data."""

from app.retrieval.base import BaseRetriever
from app.retrieval.schemas import EvidenceSource, utc_now


class MockEvidenceRetriever(BaseRetriever):
    source_type = "other"

    def retrieve(self, ingredient_query: str, *, limit: int = 10) -> list[EvidenceSource]:
        query = ingredient_query.strip().lower() or "unknown"
        templates = [
            {
                "source_id": f"mock:pubmed:{query}:001",
                "source_type": "pubmed",
                "title": f"Mock literature screening for {ingredient_query}",
                "abstract_or_summary": (
                    "[MOCK/DEMO] Illustrative abstract for developer preview only. "
                    "Not retrieved from PubMed."
                ),
                "journal_or_registry": "Mock Journal of Fasting Research",
                "year": 2024,
                "pmid": "MOCK000001",
                "evidence_level": "C",
                "fasting_relevance": "screening_placeholder",
            },
            {
                "source_id": f"mock:clinical_trials:{query}:001",
                "source_type": "clinical_trials",
                "title": f"Mock registry scan for {ingredient_query}",
                "abstract_or_summary": (
                    "[MOCK/DEMO] Illustrative trial registry summary for preview only."
                ),
                "journal_or_registry": "ClinicalTrials.gov (mock)",
                "nct_id": "NCTMOCK0001",
                "evidence_level": "registry_screening",
                "safety_relevance": "screening_placeholder",
            },
            {
                "source_id": f"mock:review:{query}:001",
                "source_type": "review",
                "title": f"Mock narrative review context for {ingredient_query}",
                "abstract_or_summary": (
                    "[MOCK/DEMO] High-level review placeholder for fasting-compatible drink research."
                ),
                "journal_or_registry": "Internal mock corpus",
                "year": 2023,
                "evidence_level": "narrative",
            },
        ]
        now = utc_now()
        out: list[EvidenceSource] = []
        for raw in templates[: max(1, limit)]:
            citation = (
                f"[MOCK/DEMO] {raw['title']}. "
                f"Demonstration source_id={raw['source_id']}; not a live retrieval."
            )
            out.append(
                EvidenceSource(
                    source_id=raw["source_id"],
                    source_type=raw["source_type"],
                    title=raw["title"],
                    abstract_or_summary=raw.get("abstract_or_summary"),
                    authors=["Mock Author et al."],
                    journal_or_registry=raw.get("journal_or_registry"),
                    year=raw.get("year"),
                    url=None,
                    doi=None,
                    pmid=raw.get("pmid"),
                    nct_id=raw.get("nct_id"),
                    ingredient_query=ingredient_query,
                    retrieved_at=now,
                    relevance_score=0.5,
                    evidence_level=raw.get("evidence_level"),
                    safety_relevance=raw.get("safety_relevance"),
                    fasting_relevance=raw.get("fasting_relevance"),
                    citation_text=citation,
                    raw_metadata={"adapter": "mock", "demo": True},
                    is_mock=True,
                )
            )
        return out
