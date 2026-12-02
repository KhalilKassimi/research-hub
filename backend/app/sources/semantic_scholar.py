"""Semantic Scholar Graph API. Keyless use shares a busy pool, so 429s are common:
retry briefly, then let the fan-out mark the source failed."""
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings
from app.schemas import Paper
from app.search.normalize import normalize_doi
from app.sources.base import Source

FIELDS = "title,abstract,authors,year,venue,openAccessPdf,externalIds,url"


def parse_paper(d: Dict[str, Any]) -> Optional[Paper]:
    title = (d.get("title") or "").strip()
    pid = d.get("paperId")
    if not title or not pid:
        return None
    ext = d.get("externalIds") or {}
    pdf = (d.get("openAccessPdf") or {}).get("url") or None
    return Paper(
        id=f"s2:{pid}",
        title=title,
        authors=[a["name"] for a in (d.get("authors") or []) if a.get("name")],
        year=d.get("year"),
        source="semantic_scholar",
        abstract=(d.get("abstract") or "").strip() or None,
        doi=normalize_doi(ext.get("DOI")),
        url=d.get("url") or f"https://www.semanticscholar.org/paper/{pid}",
        oa_pdf_url=pdf,
        language=None,
    )


class SemanticScholar(Source):
    name = "semantic_scholar"
    min_interval_s = 1.0  # shared public pool: about 1 request/second
    max_retries = 3

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        # A free key (SEMANTIC_SCHOLAR_API_KEY) gives a dedicated rate limit instead of the shared pool.
        headers = {"x-api-key": settings.semantic_scholar_api_key} if settings.semantic_scholar_api_key else None
        # Without a key the shared pool rarely frees up within seconds: retry once, then give up
        # instead of making every search wait for the full timeout.
        self.max_retries = 3 if headers else 1
        data = await self.get_json(client, "https://api.semanticscholar.org/graph/v1/paper/search",
                                   params={"query": query, "limit": 25, "fields": FIELDS}, headers=headers)
        return [p for p in (parse_paper(d) for d in data.get("data") or []) if p]
