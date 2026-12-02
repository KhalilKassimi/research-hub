"""Citation enforcement. The model returns claims that point at numbered sources;
this module keeps only claims backed by a real source we sent it, and renders the
citations itself, so a citation can never point at an invented paper."""
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence

from app.schemas import Paper

LANG_NAMES = {"fr": "French", "ar": "Arabic", "en": "English"}

NO_ABSTRACT = {
    "fr": "Pas de résumé disponible pour ce document : impossible de le synthétiser sans inventer son contenu.",
    "ar": "لا يتوفر ملخص لهذه الوثيقة، ولا يمكن تلخيصها دون اختلاق محتواها.",
    "en": "No abstract is available for this document, so it can't be summarized without inventing its content.",
}

# Any citation-looking marker the model might write into the text itself.
_MARKER = re.compile(r"\s*\[(?:\d+\s*[,;–-]?\s*)+\]")

CLAIMS_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "sources": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["text", "sources"],
            },
        }
    },
    "required": ["claims"],
}


@dataclass
class Claim:
    text: str
    sources: List[int] = field(default_factory=list)  # 1-based source numbers


def clean_text(text: str) -> str:
    text = _MARKER.sub("", text or "")
    return re.sub(r"\s+", " ", text).strip()


def validate_claims(raw: Any, n_sources: int) -> List[Claim]:
    """Keep only well-formed claims whose citations point at sources 1..n_sources.
    Unknown source numbers are dropped; a claim left with no valid source is dropped."""
    claims: List[Claim] = []
    items = raw.get("claims") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return claims
    for item in items:
        if not isinstance(item, dict):
            continue
        text = clean_text(str(item.get("text", "")))
        srcs = item.get("sources") or []
        if not isinstance(srcs, list):
            continue
        valid = sorted({s for s in srcs if isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= n_sources})
        if text and valid:
            claims.append(Claim(text=text, sources=valid))
    return claims


def every_claim_cited(claims: Sequence[Claim], n_sources: int) -> bool:
    return bool(claims) and all(c.sources and all(1 <= s <= n_sources for s in c.sources) for c in claims)


def _source_block(papers: Sequence[Paper]) -> str:
    blocks = []
    for i, p in enumerate(papers, 1):
        authors = ", ".join(p.authors[:3]) or "unknown"
        blocks.append(f"[{i}] Title: {p.title}\nAuthors: {authors}\nYear: {p.year or 'unknown'}\n"
                      f"Abstract: {p.abstract}")
    return "\n\n".join(blocks)


RULES = """Rules:
- Use ONLY the information in the sources below. Do not add facts, numbers, places, methods or conclusions that are not stated in them.
- Every claim must list in "sources" the number(s) of the source(s) that state it.
- Do not write citation markers like [1] inside "text"; use the "sources" field.
- If the sources do not say something, leave it out instead of guessing.
- Write in {lang}, in a neutral academic register, even if a source is in another language.
- Use correct spelling with all accents and diacritics (e.g. "économie", not "economie"), even if the student typed the topic without them."""


def summary_prompt(paper: Paper, lang: str) -> str:
    return (
        f"You help a student decide whether this paper is useful for their research.\n"
        f"Summarize source [1] in 5 to 8 short claims (one sentence each): research question, "
        f"context or data, method, main findings, and limits when the abstract states them.\n\n"
        f"{RULES.format(lang=LANG_NAMES.get(lang, 'French'))}\n\nSource:\n{_source_block([paper])}"
    )


def synthesis_prompt(papers: Sequence[Paper], lang: str, query: str) -> str:
    return (
        f"A student researches: \"{query}\".\n"
        f"Write a synthesis of the {len(papers)} sources below as 5 to 9 claims that together read as one "
        f"paragraph: what the literature covers, where sources agree, where they differ, and gaps visible "
        f"from these abstracts. Prefer claims supported by several sources and cite all of them.\n\n"
        f"{RULES.format(lang=LANG_NAMES.get(lang, 'French'))}\n\nSources:\n{_source_block(papers)}"
    )


def render_claims(claims: Sequence[Claim], *, as_lines: bool) -> str:
    parts = [f"{c.text} [{', '.join(str(s) for s in c.sources)}]" for c in claims]
    return "\n".join(parts) if as_lines else " ".join(parts)
