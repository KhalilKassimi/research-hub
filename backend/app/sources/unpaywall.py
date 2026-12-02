"""Unpaywall: find a legal open-access PDF for results that have a DOI but no PDF yet.
Runs after merge on the final result list, a few lookups at a time, inside a short
total budget; a slow or failing Unpaywall never blocks the search."""
import asyncio
import logging
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings
from app.schemas import Paper

log = logging.getLogger("unpaywall")

# DataCite DOIs (not in Unpaywall's Crossref-based index): lookups would only 404.
SKIP_PREFIXES = ("10.83129/", "10.70675/", "10.5281/", "10.13140/")
CONCURRENCY = 5
TOTAL_BUDGET_S = 3.0


def needs_lookup(p: Paper) -> bool:
    return bool(p.doi) and not p.oa_pdf_url and not p.doi.startswith(SKIP_PREFIXES)


def pdf_from_record(data: Dict[str, Any]) -> Optional[str]:
    """Only a real PDF link: a landing page would mislead a student looking for the full text."""
    best = data.get("best_oa_location") or {}
    url = best.get("url_for_pdf")
    if url:
        return url
    for loc in data.get("oa_locations") or []:
        if loc.get("url_for_pdf"):
            return loc["url_for_pdf"]
    return None


async def _lookup(client: httpx.AsyncClient, sem: asyncio.Semaphore, doi: str) -> Optional[str]:
    async with sem:
        resp = await client.get(f"https://api.unpaywall.org/v2/{doi}", params={"email": settings.contact_email})
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return pdf_from_record(resp.json())


async def enrich(papers: List[Paper]) -> Optional[str]:
    """Fill oa_pdf_url in place. Returns 'ok' / 'failed', or None when nothing was looked up."""
    if not settings.contact_email:
        return None
    todo = [p for p in papers if needs_lookup(p)]
    if not todo:
        return None
    sem = asyncio.Semaphore(CONCURRENCY)
    headers = {"User-Agent": f"ResearchHub/0.1 (mailto:{settings.contact_email})"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(4.0), headers=headers) as client:
        tasks = [asyncio.ensure_future(_lookup(client, sem, p.doi)) for p in todo]  # type: ignore[arg-type]
        done, pending = await asyncio.wait(tasks, timeout=TOTAL_BUDGET_S)
        for t in pending:
            t.cancel()
    errors = 0
    for p, t in zip(todo, tasks):
        if t in done and not t.cancelled() and t.exception() is None:
            if t.result():
                p.oa_pdf_url = t.result()
        else:
            errors += 1
    if errors:
        log.info("unpaywall: %d of %d lookups failed or timed out", errors, len(todo))
    # "failed" only when nothing at all came back.
    return "failed" if errors == len(todo) else "ok"
