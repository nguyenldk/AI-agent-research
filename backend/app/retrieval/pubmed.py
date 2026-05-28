"""PubMed E-utilities adapter (live only when RETRIEVAL_MODE=live_optional)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from app.retrieval.base import BaseRetriever
from app.retrieval.normalize import normalize_pubmed_article
from app.retrieval.schemas import EvidenceSource

PUBMED_ESEARCH_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_ESUMMARY_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
DEFAULT_TOOL = "fasting_drink_research"
DEFAULT_EMAIL = "dev@localhost.invalid"


def build_esearch_url(
    ingredient_query: str,
    *,
    retmax: int = 10,
    tool: str = DEFAULT_TOOL,
    email: str = DEFAULT_EMAIL,
) -> str:
    """Construct PubMed esearch URL (tested without network)."""
    term = (
        f"({ingredient_query}) AND "
        '(fasting OR hydration OR "intermittent fasting")'
    )
    params = {
        "db": "pubmed",
        "term": term,
        "retmax": str(retmax),
        "retmode": "json",
        "tool": tool,
        "email": email,
    }
    return f"{PUBMED_ESEARCH_BASE}?{urllib.parse.urlencode(params)}"


def build_esummary_url(
    pmids: list[str],
    *,
    tool: str = DEFAULT_TOOL,
    email: str = DEFAULT_EMAIL,
) -> str:
    """Construct PubMed esummary URL for a list of PMIDs."""
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "json",
        "tool": tool,
        "email": email,
    }
    return f"{PUBMED_ESUMMARY_BASE}?{urllib.parse.urlencode(params)}"


def _http_get_json(url: str, *, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": DEFAULT_TOOL})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def parse_esearch_pmids(payload: dict[str, Any]) -> list[str]:
    result = payload.get("esearchresult", {})
    ids = result.get("idlist", [])
    return [str(i) for i in ids]


def parse_esummary_articles(payload: dict[str, Any]) -> list[dict[str, Any]]:
    result = payload.get("result", {})
    uids = [uid for uid in result.get("uids", []) if uid != "uids"]
    articles: list[dict[str, Any]] = []
    for uid in uids:
        item = result.get(uid)
        if isinstance(item, dict):
            articles.append(item)
    return articles


class PubMedRetriever(BaseRetriever):
    source_type = "pubmed"

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._fetch_json = _http_get_json

    def retrieve(self, ingredient_query: str, *, limit: int = 10) -> list[EvidenceSource]:
        search_url = build_esearch_url(ingredient_query, retmax=limit)
        search_payload = self._fetch_json(search_url, timeout=self.timeout_seconds)
        pmids = parse_esearch_pmids(search_payload)[:limit]
        if not pmids:
            return []
        summary_url = build_esummary_url(pmids)
        summary_payload = self._fetch_json(summary_url, timeout=self.timeout_seconds)
        return self._normalize_summaries(ingredient_query, parse_esummary_articles(summary_payload))

    def _normalize_summaries(
        self,
        ingredient_query: str,
        articles: list[dict[str, Any]],
    ) -> list[EvidenceSource]:
        out: list[EvidenceSource] = []
        for article in articles:
            pmid = str(article.get("uid", ""))
            if not pmid:
                continue
            title = article.get("title") or f"PubMed record {pmid}"
            journal = article.get("fulljournalname") or article.get("source")
            year_raw = article.get("pubdate", "")
            year = None
            if year_raw and str(year_raw)[:4].isdigit():
                year = int(str(year_raw)[:4])
            authors = []
            for author in article.get("authors", []) or []:
                name = author.get("name")
                if name:
                    authors.append(name)
            out.append(
                normalize_pubmed_article(
                    ingredient_query=ingredient_query,
                    pmid=pmid,
                    title=title,
                    abstract=None,
                    authors=authors,
                    journal=journal,
                    year=year,
                    doi=article.get("elocationid"),
                    raw=article,
                )
            )
        return out
