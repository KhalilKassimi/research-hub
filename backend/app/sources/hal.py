"""HAL — French open archive (papers, theses, communications). Keyless Solr API."""
import re
from typing import Any, Dict, List, Optional

import httpx

from app.schemas import Paper
from app.search.normalize import normalize_doi
from app.sources.base import Source

FIELDS = "docid,title_s,authFullName_s,producedDate_s,abstract_s,uri_s,doiId_s,docType_s,language_s,fileMain_s"


def _first(v: Any) -> Optional[str]:
    if isinstance(v, list):
        v = v[0] if v else None
    return re.sub(r"\s+", " ", str(v)).strip() if v else None


def parse_doc(d: Dict[str, Any]) -> Optional[Paper]:
    title = _first(d.get("title_s"))
    if not title or not d.get("docid"):
        return None
    m = re.match(r"(\d{4})", d.get("producedDate_s") or "")
    lang = (_first(d.get("language_s")) or "").lower()[:2] or None
    return Paper(
        id=f"hal:{d['docid']}",
        title=title,
        authors=[a for a in (d.get("authFullName_s") or []) if a],
        year=int(m.group(1)) if m else None,
        source="hal",
        abstract=_first(d.get("abstract_s")),
        doi=normalize_doi(d.get("doiId_s")),
        url=d.get("uri_s"),
        oa_pdf_url=d.get("fileMain_s") or None,  # HAL hosts the full text itself
        language=lang,
    )


class Hal(Source):
    name = "hal"
    min_interval_s = 0.2

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        data = await self.get_json(client, "https://api.archives-ouvertes.fr/search/",
                                   params={"q": query, "rows": 25, "wt": "json", "fl": FIELDS})
        return [p for p in (parse_doc(d) for d in (data.get("response") or {}).get("docs", [])) if p]
