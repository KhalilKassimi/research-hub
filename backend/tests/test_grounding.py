"""Summary-citation check: every claim shown to a student must cite a real source."""
import pytest

from app.ai import gemini
from app.ai import service as ai
from app.ai.grounding import Claim, clean_text, every_claim_cited, render_claims, validate_claims
from app.schemas import Paper
from app.search.service import PAPER_MEMORY


def test_claims_without_sources_are_dropped():
    raw = {"claims": [{"text": "Backed claim.", "sources": [1]}, {"text": "Unbacked claim.", "sources": []}]}
    claims = validate_claims(raw, n_sources=2)
    assert [c.text for c in claims] == ["Backed claim."]


def test_invented_source_numbers_are_removed():
    raw = {"claims": [
        {"text": "Mixed.", "sources": [2, 7, 0, -1]},
        {"text": "Only invented.", "sources": [9]},
        {"text": "Bool is not a source.", "sources": [True]},
        {"text": "String is not a source.", "sources": ["1"]},
    ]}
    claims = validate_claims(raw, n_sources=3)
    assert len(claims) == 1
    assert claims[0].sources == [2]


def test_markers_written_by_the_model_are_stripped():
    assert clean_text("Water use rose by 20% [1]. ") == "Water use rose by 20%."
    assert clean_text("Two papers agree [1, 3] here [2-4].") == "Two papers agree here."
    raw = {"claims": [{"text": "[3] only a marker", "sources": [1]}]}
    assert validate_claims(raw, 1)[0].text == "only a marker"


def test_malformed_model_output_yields_no_claims():
    for raw in (None, [], "text", {"claims": "x"}, {"claims": [None, 3, {"text": ""}]}, {"other": []}):
        assert validate_claims(raw, 2) == []
    assert not every_claim_cited([], 2)


def test_render_puts_a_citation_after_every_claim():
    claims = [Claim("First.", [1]), Claim("Second.", [1, 2])]
    assert render_claims(claims, as_lines=True) == "First. [1]\nSecond. [1, 2]"
    assert render_claims(claims, as_lines=False) == "First. [1] Second. [1, 2]"


@pytest.fixture
def papers():
    ps = [
        Paper(id="t:1", title="With abstract A", source="toubkal", abstract="A says X.", url="https://a"),
        Paper(id="t:2", title="No abstract", source="toubkal", abstract=None, url="https://b"),
        Paper(id="t:3", title="With abstract C", source="openalex", abstract="C says Y.", url="https://c"),
    ]
    PAPER_MEMORY.update({p.id: p for p in ps})
    yield ps
    for p in ps:
        PAPER_MEMORY.pop(p.id, None)


async def test_no_abstract_never_calls_the_model(papers, monkeypatch):
    async def boom(*a, **k):
        raise AssertionError("model must not be called for a paper without abstract")
    monkeypatch.setattr(gemini, "generate_json", boom)
    resp = await ai.summarize(["t:2", "missing"], "fr", session=None)
    assert resp.summaries[0].status == "no_abstract"
    assert "Pas de résumé" in resp.summaries[0].summary
    assert resp.summaries[1].status == "not_found" and resp.summaries[1].summary is None


async def test_summary_lines_all_carry_a_citation(papers, monkeypatch):
    async def fake(prompt, schema, **k):
        assert "A says X." in prompt and "C says Y." not in prompt
        return {"claims": [{"text": "A says X [2].", "sources": [1]}, {"text": "Invented.", "sources": [5]}]}
    monkeypatch.setattr(gemini, "generate_json", fake)
    resp = await ai.summarize(["t:1"], "fr", session=None)
    s = resp.summaries[0]
    assert s.status == "ok"
    assert s.summary == "A says X. [1]"
    assert s.references[0].url == "https://a"


async def test_summary_with_no_citable_claim_fails_instead_of_showing_text(papers, monkeypatch):
    async def fake(prompt, schema, **k):
        return {"claims": [{"text": "Uncited.", "sources": []}]}
    monkeypatch.setattr(gemini, "generate_json", fake)
    resp = await ai.summarize(["t:1"], "en", session=None)
    assert resp.summaries[0].status == "failed" and resp.summaries[0].summary is None


async def test_synthesis_renumbers_and_lists_only_cited_papers(papers, monkeypatch):
    async def fake(prompt, schema, **k):
        # Sources sent: [1]=t:1, [2]=t:3 (t:2 has no abstract and is excluded).
        return {"claims": [{"text": "C finds Y.", "sources": [2]}, {"text": "Both agree.", "sources": [1, 2, 9]}]}
    monkeypatch.setattr(gemini, "generate_json", fake)
    resp = await ai.synthesize(["t:1", "t:2", "t:3"], "fr", "q-renumber", session=None)
    assert resp.synthesis == "C finds Y. [1] Both agree. [1, 2]"
    assert [(c.n, c.paper_id) for c in resp.citations] == [(1, "t:3"), (2, "t:1")]
    assert resp.excluded == ["t:2"]


async def test_synthesis_needs_two_abstracts(papers):
    with pytest.raises(ai.NotEnoughSources):
        await ai.synthesize(["t:1", "t:2"], "fr", None, session=None)
