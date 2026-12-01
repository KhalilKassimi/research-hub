from app.schemas import Paper
from app.search.merge import dedupe, merge_and_rank
from app.search.normalize import normalize_doi, normalize_title
from app.sources.openalex import parse_work, rebuild_abstract
from app.sources.toubkal import parse_item


def P(**kw) -> Paper:
    base = dict(id=f"{kw.get('source', 'openalex')}:{kw.get('title', 'x')}", source="openalex")
    base.update(kw)
    return Paper(**base)


def test_normalize_doi_variants():
    assert normalize_doi("https://doi.org/10.1000/ABC") == "10.1000/abc"
    assert normalize_doi("http://dx.doi.org/10.1000/abc") == "10.1000/abc"
    assert normalize_doi("doi:10.1000/abc") == "10.1000/abc"
    assert normalize_doi("not a doi") is None
    assert normalize_doi(None) is None


def test_normalize_title_ignores_accents_case_punctuation():
    assert normalize_title("Gestion de l'Eau : Étude!") == normalize_title("gestion de l eau etude")


def test_dedupe_by_doi_across_sources_and_fills_gaps():
    a = P(title="Water management in Morocco", doi="https://doi.org/10.1/X", source="openalex", abstract=None)
    b = P(title="Water Management in Morocco (thesis)", doi="10.1/x", source="toubkal",
          abstract="An abstract.", id="toubkal:1")
    out = dedupe([a, b])
    assert len(out) == 1
    assert out[0].doi == "10.1/x"
    assert out[0].id == "doi:10.1/x"
    assert out[0].abstract == "An abstract."
    assert {out[0].source, *out[0].also_in} == {"openalex", "toubkal"}


def test_dedupe_by_title_when_doi_missing():
    a = P(title="Énergie solaire au Maroc", source="toubkal", id="toubkal:1")
    b = P(title="energie solaire au maroc", source="openalex", id="openalex:W1", doi="10.5/abc")
    out = dedupe([a, b])
    assert len(out) == 1
    assert out[0].doi == "10.5/abc"


def test_same_title_different_dois_are_kept_apart():
    a = P(title="Introduction", doi="10.1/a", id="openalex:1")
    b = P(title="Introduction", doi="10.1/b", id="openalex:2")
    assert len(dedupe([a, b])) == 2


def test_rank_prefers_relevant_recent_open_access():
    relevant = P(title="Deep learning for crop yield prediction", year=2024, oa_pdf_url="https://x/pdf", id="o:1")
    old_irrelevant = P(title="A history of medieval poetry", year=1990, id="o:2")
    ranked = merge_and_rank("crop yield deep learning", {"openalex": [old_irrelevant, relevant]}, now_year=2026)
    assert ranked[0].id == "o:1"


def test_merge_respects_limit_and_survives_empty_sources():
    many = [P(title=f"Paper {i}", id=f"o:{i}") for i in range(50)]
    ranked = merge_and_rank("paper", {"openalex": many, "toubkal": []}, limit=30)
    assert len(ranked) == 30
    assert merge_and_rank("anything", {}) == []


def test_openalex_parser_rebuilds_abstract_and_never_invents_fields():
    assert rebuild_abstract({"world": [1], "hello": [0]}) == "hello world"
    work = {
        "id": "https://openalex.org/W123", "doi": "https://doi.org/10.9/Z", "title": "T",
        "publication_year": 2020, "authorships": [{"author": {"display_name": "A. B."}}],
        "abstract_inverted_index": None, "primary_location": {"landing_page_url": "https://pub/x"},
        "open_access": {"is_oa": False, "oa_url": None}, "best_oa_location": None, "language": "en",
    }
    p = parse_work(work)
    assert p.id == "openalex:W123" and p.doi == "10.9/z" and p.abstract is None and p.oa_pdf_url is None
    assert parse_work({"id": "W1", "title": None}) is None


def test_toubkal_parser():
    item = {
        "uuid": "u-1", "handle": "123/4",
        "metadata": {
            "dc.title": [{"value": "Gestion  de\nl'eau"}],
            "dc.contributor.author": [{"value": "X Y"}],
            "dc.date.issued": [{"value": "2018-05"}],
            "dc.identifier.uri": [{"value": "https://toubkal.imist.ma/handle/123/4"},
                                  {"value": "https://doi.org/10.83129/toubkal-1"}],
            "dc.language.iso": [{"value": "Fr"}],
        },
    }
    p = parse_item(item)
    assert p.title == "Gestion de l'eau"
    assert p.year == 2018 and p.language == "fr" and p.doi == "10.83129/toubkal-1"
    assert p.url == "https://toubkal.imist.ma/handle/123/4"
    assert p.abstract is None
