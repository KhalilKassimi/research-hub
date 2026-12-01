"""Merge results from several sources, de-duplicate (DOI first, normalized title
fallback) and rank by relevance + recency + open-access availability."""
import datetime as dt
from typing import Dict, List, Optional, Sequence

from app.schemas import Paper
from app.search.normalize import normalize_doi, normalize_title, tokens


def _richness(p: Paper) -> int:
    return (3 * bool(p.abstract) + bool(p.doi) + 2 * bool(p.oa_pdf_url)
            + bool(p.authors) + bool(p.year))


def _combine(a: Paper, b: Paper) -> Paper:
    """Keep the richer record as base and fill its gaps from the other one."""
    base, other = (a, b) if _richness(a) >= _richness(b) else (b, a)
    merged = base.model_copy(deep=True)
    for field in ("abstract", "doi", "oa_pdf_url", "year", "language", "url"):
        if not getattr(merged, field) and getattr(other, field):
            setattr(merged, field, getattr(other, field))
    if not merged.authors and other.authors:
        merged.authors = list(other.authors)
    seen = {merged.source, *merged.also_in}
    for s in [other.source, *other.also_in]:
        if s not in seen:
            merged.also_in.append(s)
            seen.add(s)
    return merged


def dedupe(papers: Sequence[Paper]) -> List[Paper]:
    out: List[Paper] = []
    by_doi: Dict[str, int] = {}
    by_title: Dict[str, int] = {}
    for p in papers:
        doi = normalize_doi(p.doi)
        title_key = normalize_title(p.title)
        idx: Optional[int] = None
        if doi and doi in by_doi:
            idx = by_doi[doi]
        elif title_key and title_key in by_title:
            existing_doi = out[by_title[title_key]].doi
            # Same title but two different DOIs = two different works.
            if not (doi and existing_doi and doi != existing_doi):
                idx = by_title[title_key]
        if idx is None:
            q = p.model_copy(deep=True)
            q.doi = doi
            out.append(q)
            idx = len(out) - 1
        else:
            out[idx] = _combine(out[idx], p.model_copy(update={"doi": doi}))
        cur = out[idx]
        if cur.doi:
            by_doi[cur.doi] = idx
        if title_key:
            by_title[title_key] = idx
    for p in out:
        if p.doi:
            p.id = f"doi:{p.doi}"
    return out


def relevance(query: str, p: Paper) -> float:
    q = set(tokens(query))
    if not q:
        return 0.0
    title_hit = len(q & set(tokens(p.title))) / len(q)
    abs_hit = len(q & set(tokens(p.abstract or ""))) / len(q)
    return 0.7 * title_hit + 0.3 * abs_hit


def score(query: str, p: Paper, position_score: float, now_year: Optional[int] = None) -> float:
    now_year = now_year or dt.date.today().year
    recency = 0.0
    if p.year:
        recency = max(0.0, 1.0 - max(0, now_year - p.year) / 15.0)
    oa = 1.0 if p.oa_pdf_url else 0.0
    multi = min(len(p.also_in), 2) / 2
    return (0.55 * relevance(query, p) + 0.15 * position_score + 0.15 * recency
            + 0.10 * oa + 0.05 * multi)


def _key(p: Paper) -> List[str]:
    return [k for k in (normalize_doi(p.doi), normalize_title(p.title)) if k]


def merge_and_rank(query: str, per_source: Dict[str, List[Paper]], limit: int = 30,
                   now_year: Optional[int] = None) -> List[Paper]:
    # Interleave sources by their own rank so no single source dominates, and
    # remember each paper's best in-source position (1.0 = top of its source).
    flat: List[Paper] = []
    best_pos: Dict[str, float] = {}
    max_len = max((len(v) for v in per_source.values()), default=0)
    for i in range(max_len):
        for papers in per_source.values():
            if i < len(papers):
                p = papers[i]
                flat.append(p)
                pos = 1.0 - i / len(papers)
                for k in _key(p):
                    best_pos[k] = max(best_pos.get(k, 0.0), pos)
    merged = dedupe(flat)

    def pos_of(p: Paper) -> float:
        return max((best_pos.get(k, 0.0) for k in _key(p)), default=0.0)

    merged.sort(key=lambda p: score(query, p, pos_of(p), now_year), reverse=True)
    return merged[:limit]
