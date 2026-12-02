"""Per-paper summaries (cached 30 days in Postgres) and multi-paper synthesis."""
import datetime as dt
import logging
from collections import OrderedDict
from typing import Dict, List, Optional, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import gemini
from app.ai.grounding import (CLAIMS_SCHEMA, NO_ABSTRACT, every_claim_cited, render_claims, summary_prompt,
                              synthesis_prompt, validate_claims)
from app.config import settings
from app.models import PaperRow, SummaryRow
from app.schemas import (Paper, PaperSummary, Reference, SummarizeResponse, SynthesizeResponse)
from app.search.service import PAPER_MEMORY

log = logging.getLogger("ai")

_SYNTH_CACHE: "OrderedDict[Tuple[str, str, str], SynthesizeResponse]" = OrderedDict()
_SYNTH_CACHE_MAX = 200


class NotEnoughSources(Exception):
    pass


def _ref(n: int, p: Paper) -> Reference:
    return Reference(n=n, paper_id=p.id, title=p.title, url=p.url, year=p.year, authors=p.authors[:3])


async def get_papers(ids: Sequence[str], session: Optional[AsyncSession]) -> Dict[str, Paper]:
    found = {i: PAPER_MEMORY[i] for i in ids if i in PAPER_MEMORY}
    missing = [i for i in ids if i not in found]
    if missing and session is not None:
        rows = (await session.execute(select(PaperRow).where(PaperRow.id.in_(missing)))).scalars().all()
        for r in rows:
            p = Paper(id=r.id, title=r.title, authors=r.authors or [], year=r.year, source=r.source,
                      abstract=r.abstract, doi=r.doi, url=r.url, oa_pdf_url=r.oa_pdf_url,
                      language=r.language, also_in=r.also_in or [])
            found[p.id] = p
            PAPER_MEMORY[p.id] = p
    return found


async def _cached_summary(session: Optional[AsyncSession], paper_id: str, lang: str) -> Optional[str]:
    if session is None:
        return None
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=settings.summary_cache_days)
    try:
        return (await session.execute(
            select(SummaryRow.summary).where(SummaryRow.paper_id == paper_id, SummaryRow.language == lang,
                                             SummaryRow.created_at >= cutoff)
        )).scalar_one_or_none()
    except Exception as exc:
        log.warning("summary cache read failed: %s", exc)
        await session.rollback()
        return None


async def _store_summary(session: Optional[AsyncSession], paper_id: str, lang: str, text: str) -> None:
    if session is None:
        return
    try:
        stmt = pg_insert(SummaryRow).values(paper_id=paper_id, language=lang, summary=text,
                                            model=settings.gemini_model)
        await session.execute(stmt.on_conflict_do_update(
            constraint="uq_summary_paper_lang",
            set_={"summary": stmt.excluded.summary, "model": stmt.excluded.model, "created_at": func.now()},
        ))
        await session.commit()
    except Exception as exc:  # e.g. paper only in memory, not in the papers table
        log.warning("summary cache write failed: %s", exc)
        await session.rollback()


async def summarize_one(p: Paper, lang: str) -> str:
    raw = await gemini.generate_json(summary_prompt(p, lang), CLAIMS_SCHEMA)
    claims = validate_claims(raw, n_sources=1)
    if not every_claim_cited(claims, 1):
        raise gemini.AIError("model returned no citable claim")
    return render_claims(claims[:8], as_lines=True)


async def summarize(ids: List[str], lang: str, session: Optional[AsyncSession]) -> SummarizeResponse:
    papers = await get_papers(ids, session)
    out: List[PaperSummary] = []
    quota_hit = False
    for pid in dict.fromkeys(ids):  # dedupe, keep order
        p = papers.get(pid)
        if p is None:
            out.append(PaperSummary(paper_id=pid, summary=None, language=lang, status="not_found"))
            continue
        refs = [_ref(1, p)]
        if not p.abstract:
            out.append(PaperSummary(paper_id=pid, summary=NO_ABSTRACT[lang], language=lang,
                                    status="no_abstract", references=refs))
            continue
        cached = await _cached_summary(session, pid, lang)
        if cached:
            out.append(PaperSummary(paper_id=pid, summary=cached, language=lang, references=refs, cached=True))
            continue
        if quota_hit:
            out.append(PaperSummary(paper_id=pid, summary=None, language=lang, status="failed", error="quota"))
            continue
        try:
            text = await summarize_one(p, lang)
        except gemini.AIQuotaError:
            quota_hit = True
            out.append(PaperSummary(paper_id=pid, summary=None, language=lang, status="failed", error="quota"))
            continue
        except gemini.AIError as exc:
            log.warning("summary failed for %s: %s", pid, exc)
            out.append(PaperSummary(paper_id=pid, summary=None, language=lang, status="failed",
                                    error="not_configured" if isinstance(exc, gemini.AINotConfigured) else "ai_error"))
            continue
        await _store_summary(session, pid, lang, text)
        out.append(PaperSummary(paper_id=pid, summary=text, language=lang, references=refs))
    return SummarizeResponse(summaries=out)


async def synthesize(ids: List[str], lang: str, query: Optional[str],
                     session: Optional[AsyncSession]) -> SynthesizeResponse:
    unique = list(dict.fromkeys(ids))
    papers = await get_papers(unique, session)
    usable = [papers[i] for i in unique if i in papers and papers[i].abstract]
    excluded = [i for i in unique if i not in papers or not papers[i].abstract]
    if len(usable) < 2:
        raise NotEnoughSources("at least two papers with an abstract are needed")

    key = ("|".join(p.id for p in usable), lang, (query or "").strip().lower())
    if key in _SYNTH_CACHE:
        _SYNTH_CACHE.move_to_end(key)
        return _SYNTH_CACHE[key]

    raw = await gemini.generate_json(synthesis_prompt(usable, lang, query or ""), CLAIMS_SCHEMA, temperature=0.3)
    claims = validate_claims(raw, n_sources=len(usable))
    if not every_claim_cited(claims, len(usable)):
        raise gemini.AIError("model returned no citable claim")

    # Renumber citations in order of first appearance, and list only cited papers.
    order: Dict[int, int] = {}
    for c in claims:
        for s in c.sources:
            order.setdefault(s, len(order) + 1)
    for c in claims:
        c.sources = sorted(order[s] for s in c.sources)
    citations = [_ref(new, usable[old - 1]) for old, new in sorted(order.items(), key=lambda kv: kv[1])]

    resp = SynthesizeResponse(synthesis=render_claims(claims, as_lines=False), citations=citations,
                              language=lang, excluded=excluded)
    _SYNTH_CACHE[key] = resp
    if len(_SYNTH_CACHE) > _SYNTH_CACHE_MAX:
        _SYNTH_CACHE.popitem(last=False)
    return resp
