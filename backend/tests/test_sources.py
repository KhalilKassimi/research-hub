import asyncio

import pytest

from app.config import settings
from app.schemas import Paper
from app.search import service
from app.sources import unpaywall
from app.sources.base import Source, SourceError
from app.sources.hal import parse_doc
from app.sources.semantic_scholar import parse_paper
from app.sources.thesesfr import parse_these


def test_semantic_scholar_parser():
    p = parse_paper({
        "paperId": "abc", "title": "Water in Morocco", "abstract": None, "year": 2020,
        "authors": [{"name": "A. Bennouna"}, {"name": None}],
        "externalIds": {"DOI": "10.34874/IMIST.PRSM/EGSM/19383"},
        "openAccessPdf": {"url": "", "status": None}, "url": "https://www.semanticscholar.org/paper/abc",
    })
    assert p.id == "s2:abc" and p.source == "semantic_scholar"
    assert p.doi == "10.34874/imist.prsm/egsm/19383"
    assert p.authors == ["A. Bennouna"]
    assert p.abstract is None and p.oa_pdf_url is None  # empty strings never become fake links
    assert parse_paper({"paperId": "x", "title": ""}) is None


def test_hal_parser_uses_hosted_full_text():
    p = parse_doc({
        "docid": "190888", "title_s": ["Développement de l'agriculture  irriguée"],
        "authFullName_s": ["Mohammed El Alaoui"], "producedDate_s": "2006", "language_s": ["fr"],
        "uri_s": "https://hal.science/cirad-00190888v1", "fileMain_s": "https://hal.science/cirad-00190888/document",
        "abstract_s": ["Un résumé."], "doiId_s": None,
    })
    assert p.id == "hal:190888" and p.title == "Développement de l'agriculture irriguée"
    assert p.year == 2006 and p.language == "fr" and p.abstract == "Un résumé."
    assert p.oa_pdf_url == "https://hal.science/cirad-00190888/document"
    assert p.doi is None


def test_thesesfr_parser_keeps_only_defended_theses():
    base = {
        "nnt": "2009PA040215", "titrePrincipal": "Femme, eau et développement durable",
        "dateSoutenance": "18/12/2009", "auteurs": [{"prenom": "Céline", "nom": "Hervé-Bazin"}],
        "doi": "10.70675/30328062z", "status": "soutenue",
    }
    p = parse_these(base)
    assert p.id == "thesesfr:2009PA040215" and p.year == 2009
    assert p.authors == ["Céline Hervé-Bazin"]
    assert p.url == "https://theses.fr/2009PA040215"
    assert p.abstract is None  # search results carry no abstract: never invent one
    assert parse_these({**base, "status": "enCours"}) is None


def test_unpaywall_only_returns_real_pdf_links():
    assert unpaywall.pdf_from_record({"best_oa_location": {"url_for_pdf": "https://x/a.pdf", "url": "https://x"}}) == "https://x/a.pdf"
    assert unpaywall.pdf_from_record({"best_oa_location": {"url_for_pdf": None, "url": "https://landing"}}) is None
    assert unpaywall.pdf_from_record({"best_oa_location": None, "oa_locations": [{"url_for_pdf": None}, {"url_for_pdf": "https://y.pdf"}]}) == "https://y.pdf"


def test_unpaywall_lookup_selection():
    mk = lambda **kw: Paper(id="x", title="t", source="openalex", **kw)  # noqa: E731
    assert unpaywall.needs_lookup(mk(doi="10.1016/j.x"))
    assert not unpaywall.needs_lookup(mk(doi="10.1016/j.x", oa_pdf_url="https://a.pdf"))
    assert not unpaywall.needs_lookup(mk(doi=None))
    assert not unpaywall.needs_lookup(mk(doi="10.83129/toubkal-1"))  # DataCite: not in Unpaywall


async def test_unpaywall_enrich_fills_pdfs_and_survives_errors(monkeypatch):
    monkeypatch.setattr(settings, "contact_email", "student@example.org")

    async def fake_lookup(client, sem, doi):
        if doi == "10.1/boom":
            raise RuntimeError("down")
        return "https://oa/" + doi + ".pdf" if doi == "10.1/oa" else None

    monkeypatch.setattr(unpaywall, "_lookup", fake_lookup)
    papers = [Paper(id=d, title=d, source="openalex", doi=d) for d in ("10.1/oa", "10.1/closed", "10.1/boom")]
    assert await unpaywall.enrich(papers) == "ok"
    assert [p.oa_pdf_url for p in papers] == ["https://oa/10.1/oa.pdf", None, None]


class _Fake(Source):
    def __init__(self, name, papers=None, exc=None, delay=0.0):
        super().__init__()
        self.name, self._papers, self._exc, self._delay = name, papers or [], exc, delay

    async def search(self, client, query, lang):
        await asyncio.sleep(self._delay)
        if self._exc:
            raise self._exc
        return self._papers


async def test_one_failing_or_slow_source_never_breaks_the_search(monkeypatch):
    monkeypatch.setattr(settings, "contact_email", "")  # no Unpaywall in this test
    monkeypatch.setattr(settings, "source_timeout_s", 0.2)
    good = [Paper(id="openalex:1", title="Water management in Morocco", source="openalex")]
    monkeypatch.setattr(service, "SOURCES", [
        _Fake("openalex", good),
        _Fake("hal", exc=SourceError("HTTP 429 after 3 tries")),
        _Fake("thesesfr", delay=5),
    ])
    resp = await service.fan_out("water Morocco", "en")
    assert resp.sources_status == {"openalex": "ok", "hal": "failed", "thesesfr": "failed"}
    assert "429" in resp.sources_errors["hal"] and "timeout" in resp.sources_errors["thesesfr"]
    assert [p.id for p in resp.results] == ["openalex:1"]
