"""Ranking checks on real result lists captured from the live APIs (Dec 2026).
The fixture keeps bibliographic metadata only, so these test title-based ranking."""
import json
from pathlib import Path
from typing import Dict, List

import pytest

from app.schemas import Paper
from app.search.merge import merge_and_rank, phrase_match
from app.search.normalize import normalize_title, stem, stems

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "ranking_real_results.json").read_text(encoding="utf-8"))


def per_source(query: str) -> Dict[str, List[Paper]]:
    return {
        src: [Paper(id=r["id"], title=r["title"], year=r["year"], source=r["source"], doi=r["doi"],
                    oa_pdf_url="https://example.org/x.pdf" if r["has_pdf"] else None) for r in rows]
        for src, rows in FIXTURE[query].items()
    }


def top(query: str, n: int = 10) -> List[Paper]:
    return merge_and_rank(query, per_source(query), limit=n, now_year=2026)


def test_light_plural_folding():
    assert stem("energies") == "energie" and stem("eaux") == "eau" and stem("systems") == "system"
    assert stem("gas") == "gas" and stem("process") == "process"
    assert stems("Les énergies solaires") == ["energie", "solaire"]


def test_phrase_match_rewards_words_together_in_order():
    q = "gestion de l'eau au Maroc"
    assert phrase_match(q, "La gestion de l'eau au Maroc : vers un nouveau mode") == 1.0
    assert phrase_match(q, "Penser la gestion de l'eau à l'échelle des oasis du Maroc") == pytest.approx(2 / 3)
    assert phrase_match(q, "Maroc : l'eau et sa gestion") == 0.0  # same words, no run of two in order
    assert phrase_match("arganier", "L'arganier") == 0.0  # single-word queries rely on relevance alone


def test_exact_topic_titles_come_first():
    # Before phrase matching, only the top 3 had the exact phrase (4 of the top 10):
    # recency and PDF bonuses interleaved looser titles. Now the top 8 all have it.
    phrase = normalize_title("gestion de l eau au maroc")
    for p in top("gestion de l'eau au Maroc", 8):
        assert phrase in normalize_title(p.title), p.title


def test_older_foundational_work_is_not_buried_by_recency():
    titles = [p.title for p in top("gestion de l'eau au Maroc")]
    assert any(t.startswith("9 -Décentralisation de la gestion de l'eau au Maroc") for t in titles)


def test_moroccan_theses_are_not_pushed_out_for_lacking_a_pdf_link():
    # Floor, not a regression detector: Toubkal links its PDFs on its own pages only.
    toubkal = [p for p in top("arganier biodiversité") if p.source == "toubkal" or "toubkal" in p.also_in]
    assert len(toubkal) >= 3


def test_top_results_match_most_of_a_long_query():
    q = "solar energy Morocco Noor Ouarzazate"
    words = set(stems(q))
    for p in top(q, 5):
        assert len(words & set(stems(p.title))) >= 3, p.title
