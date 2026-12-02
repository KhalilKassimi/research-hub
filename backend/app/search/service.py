"""Search fan-out: query every source in parallel with a per-source timeout,
merge + dedupe + rank, and cache the result in Postgres for 24h."""
import asyncio
import datetime as dt
import hashlib
import logging
import uuid
from typing import Dict, List, Optional, Tuple

import httpx
from sqlalchemy import func, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import PaperRow, SearchResultRow, SearchRow
from app.schemas import Paper, SearchResponse
from app.search.merge import merge_and_rank
from app.search.normalize import normalize_title
from app.sources import unpaywall
from app.sources.base import Source
from app.sources.hal import Hal
from app.sources.openalex import OpenAlex
from app.sources.semantic_scholar import SemanticScholar
from app.sources.thesesfr import ThesesFr
from app.sources.toubkal import Toubkal

log = logging.getLogger("search")

# Order matters only for display of sources_status.
SOURCES: List[Source] = [OpenAlex(), SemanticScholar(), Toubkal(), Hal(), ThesesFr()]

# Papers seen in this process, so /summarize works even without a database.
PAPER_MEMORY: Dict[str, Paper] = {}


# Bump when sources or ranking change, so cached searches made with the old logic are ignored
# (they simply expire) instead of being served for up to 24h.
CACHE_VERSION = "v2"


def query_hash(query: str, lang: str) -> str:
    return hashlib.sha256(f"{CACHE_VERSION}|{lang}|{normalize_title(query)}".encode("utf-8")).hexdigest()


async def _run_source(src: Source, client: httpx.AsyncClient, query: str, lang: str) -> Tuple[str, Optional[List[Paper]], str]:
    try:
        papers = await asyncio.wait_for(src.search(client, query, lang), timeout=settings.source_timeout_s)
        return src.name, papers, ""
    except asyncio.TimeoutError:
        return src.name, None, f"timeout after {settings.source_timeout_s:.0f}s"
    except Exception as exc:  # one failed source must never break the others
        log.warning("source %s failed: %s", src.name, exc)
        return src.name, None, str(exc) or exc.__class__.__name__


async def fan_out(query: str, lang: str) -> SearchResponse:
    async with httpx.AsyncClient(timeout=httpx.Timeout(settings.source_timeout_s), follow_redirects=True) as client:
        outcomes = await asyncio.gather(*(_run_source(s, client, query, lang) for s in SOURCES))
    per_source: Dict[str, List[Paper]] = {}
    status: Dict[str, str] = {}
    errors: Dict[str, str] = {}
    for name, papers, err in outcomes:
        if papers is None:
            status[name] = "failed"
            errors[name] = err
        else:
            status[name] = "ok"
            per_source[name] = papers
    results = merge_and_rank(query, per_source, limit=settings.max_results)
    # Legal open-access PDFs for results that have a DOI but no PDF link yet.
    try:
        up = await unpaywall.enrich(results)
    except Exception as exc:  # enrichment must never break a search
        log.warning("unpaywall enrichment failed: %s", exc)
        up = "failed"
    if up:
        status["unpaywall"] = up
    return SearchResponse(query=query, lang=lang, results=results, sources_status=status, sources_errors=errors)


async def _load_cached(session: AsyncSession, qh: str) -> Optional[SearchResponse]:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=settings.search_cache_hours)
    row = (await session.execute(
        select(SearchRow).where(SearchRow.query_hash == qh, SearchRow.created_at >= cutoff)
        .order_by(SearchRow.created_at.desc()).limit(1)
    )).scalar_one_or_none()
    if row is None:
        return None
    papers = (await session.execute(
        select(PaperRow).join(SearchResultRow, SearchResultRow.paper_id == PaperRow.id)
        .where(SearchResultRow.search_id == row.id).order_by(SearchResultRow.rank)
    )).scalars().all()
    results = [Paper(id=p.id, title=p.title, authors=p.authors or [], year=p.year, source=p.source,
                     abstract=p.abstract, doi=p.doi, url=p.url, oa_pdf_url=p.oa_pdf_url,
                     language=p.language, also_in=p.also_in or []) for p in papers]
    return SearchResponse(query=row.query, lang=row.lang, results=results,
                          sources_status=row.sources_status or {}, cached=True)


async def _store(session: AsyncSession, qh: str, resp: SearchResponse) -> None:
    # Never cache a search where every source failed.
    if not any(v == "ok" for v in resp.sources_status.values()):
        return
    if resp.results:
        rows = [dict(id=p.id, doi=p.doi, title=p.title, authors=p.authors, year=p.year, source=p.source,
                     also_in=p.also_in, abstract=p.abstract, url=p.url, oa_pdf_url=p.oa_pdf_url,
                     language=p.language) for p in resp.results]
        # One multi-row upsert instead of one round-trip per paper.
        stmt = pg_insert(PaperRow).values(rows)
        update = {k: stmt.excluded[k] for k in rows[0] if k not in ("id", "doi")}
        update["fetched_at"] = func.now()
        await session.execute(stmt.on_conflict_do_update(index_elements=[PaperRow.id], set_=update))
    search = SearchRow(id=uuid.uuid4(), query=resp.query, lang=resp.lang, query_hash=qh,
                       sources_status=resp.sources_status)
    session.add(search)
    # Flush the parent row first: without an ORM relationship, SQLAlchemy does
    # not order these inserts and the FK on search_results can fail.
    await session.flush()
    if resp.results:
        await session.execute(insert(SearchResultRow), [
            {"search_id": search.id, "paper_id": p.id, "rank": i} for i, p in enumerate(resp.results)
        ])
    await session.commit()


async def search(query: str, lang: str, session: Optional[AsyncSession]) -> SearchResponse:
    qh = query_hash(query, lang)
    if session is not None:
        try:
            cached = await _load_cached(session, qh)
            if cached is not None:
                PAPER_MEMORY.update({p.id: p for p in cached.results})
                return cached
        except Exception as exc:
            log.warning("cache read failed: %s", exc)
            await session.rollback()
    resp = await fan_out(query, lang)
    PAPER_MEMORY.update({p.id: p for p in resp.results})
    if session is not None:
        try:
            await _store(session, qh, resp)
        except Exception as exc:
            log.warning("cache write failed: %s", exc)
            await session.rollback()
    return resp
