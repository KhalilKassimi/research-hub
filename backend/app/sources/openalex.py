from typing import Any, Dict, List, Optional

import httpx

from app.config import settings
from app.schemas import Paper
from app.search.normalize import normalize_doi
from app.sources.base import Source

FIELDS = ",".join([
    "id", "doi", "title", "publication_year", "authorships", "abstract_inverted_index",
    "primary_location", "open_access", "best_oa_location", "language",
])


def rebuild_abstract(inverted: Optional[Dict[str, List[int]]]) -> Optional[str]:
    """OpenAlex ships abstracts as an inverted index {word: [positions]}."""
    if not inverted:
        return None
    positions = sorted((pos, word) for word, idxs in inverted.items() for pos in idxs)
    text = " ".join(word for _, word in positions).strip()
    return text or None


def parse_work(w: Dict[str, Any]) -> Optional[Paper]:
    title = (w.get("title") or "").strip()
    if not title:
        return None
    native_id = (w.get("id") or "").rsplit("/", 1)[-1]
    doi = normalize_doi(w.get("doi"))
    primary = w.get("primary_location") or {}
    best_oa = w.get("best_oa_location") or {}
    oa = w.get("open_access") or {}
    url = primary.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else w.get("id"))
    authors = [a["author"]["display_name"] for a in (w.get("authorships") or [])
               if (a.get("author") or {}).get("display_name")]
    return Paper(
        id=f"openalex:{native_id}",
        title=title,
        authors=authors,
        year=w.get("publication_year"),
        source="openalex",
        abstract=rebuild_abstract(w.get("abstract_inverted_index")),
        doi=doi,
        url=url,
        oa_pdf_url=best_oa.get("pdf_url") or (oa.get("oa_url") if oa.get("is_oa") else None),
        language=w.get("language"),
    )


class OpenAlex(Source):
    name = "openalex"
    min_interval_s = 0.1  # 10 req/s

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        params: Dict[str, Any] = {"search": query, "per_page": 25, "select": FIELDS}
        if settings.openalex_api_key:
            params["api_key"] = settings.openalex_api_key
        if settings.contact_email:
            params["mailto"] = settings.contact_email
        data = await self.get_json(client, "https://api.openalex.org/works", params=params)
        return [p for p in (parse_work(w) for w in data.get("results", [])) if p]
