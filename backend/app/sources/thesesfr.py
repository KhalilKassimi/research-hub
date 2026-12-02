"""theses.fr — French national thesis catalogue. Search results carry no abstract,
so these theses show "no abstract" and are never sent to the AI."""
import re
from typing import Any, Dict, List, Optional

import httpx

from app.schemas import Paper
from app.search.normalize import normalize_doi
from app.sources.base import Source


def _person(p: Dict[str, Any]) -> Optional[str]:
    name = " ".join(x for x in (p.get("prenom"), p.get("nom")) if x).strip()
    return name or None


def parse_these(t: Dict[str, Any]) -> Optional[Paper]:
    # Only defended theses: one still in progress has no document to read yet.
    if t.get("status") != "soutenue":
        return None
    title = re.sub(r"\s+", " ", t.get("titrePrincipal") or "").strip()
    nnt = t.get("nnt") or t.get("id")
    if not title or not nnt:
        return None
    m = re.search(r"(\d{4})$", t.get("dateSoutenance") or "")
    return Paper(
        id=f"thesesfr:{nnt}",
        title=title,
        authors=[n for n in (_person(a) for a in t.get("auteurs") or []) if n],
        year=int(m.group(1)) if m else None,
        source="thesesfr",
        abstract=None,
        doi=normalize_doi(t.get("doi")),
        url=f"https://theses.fr/{nnt}",
        oa_pdf_url=None,
        language=None,
    )


class ThesesFr(Source):
    name = "thesesfr"
    min_interval_s = 0.3

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        data = await self.get_json(client, "https://theses.fr/api/v1/theses/recherche/",
                                   params={"q": query, "nombre": 25})
        return [p for p in (parse_these(t) for t in data.get("theses") or []) if p]
