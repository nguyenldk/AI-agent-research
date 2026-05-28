"""Normalize raw adapter payloads into EvidenceSource records."""

from typing import Any

from app.retrieval.schemas import EvidenceSource, utc_now


def normalize_pubmed_article(
    *,
    ingredient_query: str,
    pmid: str,
    title: str,
    abstract: str | None,
    authors: list[str],
    journal: str | None,
    year: int | None,
    doi: str | None,
    raw: dict[str, Any],
) -> EvidenceSource:
    url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    citation = f"{title}. {journal or 'PubMed'}"
    if year:
        citation = f"{citation} ({year}). PMID:{pmid}."
    else:
        citation = f"{citation}. PMID:{pmid}."
    return EvidenceSource(
        source_id=f"pubmed:{pmid}",
        source_type="pubmed",
        title=title,
        abstract_or_summary=abstract,
        authors=authors,
        journal_or_registry=journal,
        year=year,
        url=url,
        doi=doi,
        pmid=pmid,
        ingredient_query=ingredient_query,
        retrieved_at=utc_now(),
        relevance_score=None,
        evidence_level="literature",
        citation_text=citation,
        raw_metadata=raw,
        is_mock=False,
    )


def normalize_clinical_trial_study(
    *,
    ingredient_query: str,
    nct_id: str,
    title: str,
    summary: str | None,
    status: str | None,
    raw: dict[str, Any],
) -> EvidenceSource:
    url = f"https://clinicaltrials.gov/study/{nct_id}"
    citation = f"{title}. ClinicalTrials.gov {nct_id}."
    if status:
        citation = f"{citation} Status: {status}."
    return EvidenceSource(
        source_id=f"clinical_trials:{nct_id}",
        source_type="clinical_trials",
        title=title,
        abstract_or_summary=summary,
        journal_or_registry="ClinicalTrials.gov",
        nct_id=nct_id,
        url=url,
        ingredient_query=ingredient_query,
        retrieved_at=utc_now(),
        relevance_score=None,
        evidence_level="registry",
        safety_relevance="trial_registry",
        citation_text=citation,
        raw_metadata=raw,
        is_mock=False,
    )
