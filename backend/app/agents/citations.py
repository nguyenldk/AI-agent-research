"""Mock citations — always labeled, never presented as real evidence."""

from datetime import date


def mock_citation(
    cid: str,
    title: str,
    source_agent: str,
    excerpt: str = "",
) -> dict:
    return {
        "id": cid,
        "type": "mock",
        "title": f"[MOCK/DEMO] {title}",
        "url": None,
        "accessed_at": date.today().isoformat(),
        "excerpt": excerpt or "Demonstration citation for MVP mock mode only.",
        "is_mock": True,
        "source_agent": source_agent,
    }
