"""Toubkal — Moroccan national thesis catalogue (DSpace 7 REST API)."""
import re
from typing import Any, Dict, List, Optional

import httpx

from app.schemas import Paper
from app.search.normalize import normalize_doi
from app.sources.base import Source

BASE = "https://toubkal.imist.ma"


def _values(meta: Dict[str, Any], key: str) -> List[str]:
    return [str(v.get("value", "")).strip() for v in meta.get(key, []) if v.get("value")]


def _first(meta: Dict[str, Any], key: str) -> Optional[str]:
    vals = _values(meta, key)
    return vals[0] if vals else None


def _clean(text: Optional[str]) -> Optional[str]:
    return re.sub(r"\s+", " ", text).strip() if text else None


def parse_item(obj: Dict[str, Any]) -> Optional[Paper]:
    meta = obj.get("metadata") or {}
    title = _clean(_first(meta, "dc.title") or obj.get("name"))
    if not title:
        return None
    uris = _values(meta, "dc.identifier.uri")
    doi = next((normalize_doi(u) for u in uris if "doi.org/" in u), None) \
        or normalize_doi(_first(meta, "dc.identifier.doi"))
    handle_url = next((u for u in uris if "/handle/" in u), None)
    if not handle_url and obj.get("handle"):
        handle_url = f"{BASE}/handle/{obj['handle']}"
    m = re.match(r"(\d{4})", _first(meta, "dc.date.issued") or "")
    lang = (_first(meta, "dc.language.iso") or "").lower()[:2] or None
    return Paper(
        id=f"toubkal:{obj.get('uuid')}",
        title=title,
        authors=_values(meta, "dc.contributor.author"),
        year=int(m.group(1)) if m else None,
        source="toubkal",
        abstract=_clean(_first(meta, "dc.description.abstract")),
        doi=doi,
        url=handle_url or f"{BASE}/items/{obj.get('uuid')}",
        oa_pdf_url=None,
        language=lang,
    )


class Toubkal(Source):
    name = "toubkal"
    min_interval_s = 0.5

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        data = await self.get_json(
            client, f"{BASE}/server/api/discover/search/objects",
            params={"query": query, "dsoType": "ITEM", "size": 25},
        )
        objects = (data.get("_embedded", {}).get("searchResult", {})
                   .get("_embedded", {}).get("objects", []))
        papers = []
        for o in objects:
            item = (o.get("_embedded") or {}).get("indexableObject")
            p = parse_item(item) if item else None
            if p:
                papers.append(p)
        return papers
