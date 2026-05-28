"""ClinicalTrials.gov API v2 adapter (live only when RETRIEVAL_MODE=live_optional)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from app.retrieval.base import BaseRetriever
from app.retrieval.normalize import normalize_clinical_trial_study
from app.retrieval.schemas import EvidenceSource

CLINICAL_TRIALS_API_BASE = "https://clinicaltrials.gov/api/v2/studies"
DEFAULT_PAGE_SIZE = 10


def build_studies_search_url(
    ingredient_query: str,
    *,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> str:
    """Construct ClinicalTrials.gov v2 studies search URL (tested without network)."""
    params = {
        "query.term": f"{ingredient_query} fasting",
        "pageSize": str(page_size),
        "format": "json",
    }
    return f"{CLINICAL_TRIALS_API_BASE}?{urllib.parse.urlencode(params)}"


def _http_get_json(url: str, *, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "fasting_drink_research"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def parse_studies(payload: dict[str, Any]) -> list[dict[str, Any]]:
    studies = payload.get("studies", [])
    return studies if isinstance(studies, list) else []


def extract_study_fields(study: dict[str, Any]) -> dict[str, Any]:
    protocol = study.get("protocolSection", {})
    ident = protocol.get("identificationModule", {})
    status_mod = protocol.get("statusModule", {})
    desc = protocol.get("descriptionModule", {})
    return {
        "nct_id": ident.get("nctId"),
        "title": ident.get("briefTitle") or ident.get("officialTitle") or "Untitled study",
        "summary": desc.get("briefSummary") or desc.get("detailedDescription"),
        "status": status_mod.get("overallStatus"),
    }


class ClinicalTrialsRetriever(BaseRetriever):
    source_type = "clinical_trials"

    def __init__(self, *, timeout_seconds: float = 15.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._fetch_json = _http_get_json

    def retrieve(self, ingredient_query: str, *, limit: int = 10) -> list[EvidenceSource]:
        url = build_studies_search_url(ingredient_query, page_size=limit)
        payload = self._fetch_json(url, timeout=self.timeout_seconds)
        studies = parse_studies(payload)[:limit]
        out: list[EvidenceSource] = []
        for study in studies:
            fields = extract_study_fields(study)
            nct_id = fields.get("nct_id")
            if not nct_id:
                continue
            out.append(
                normalize_clinical_trial_study(
                    ingredient_query=ingredient_query,
                    nct_id=str(nct_id),
                    title=str(fields.get("title")),
                    summary=fields.get("summary"),
                    status=fields.get("status"),
                    raw=study,
                )
            )
        return out
