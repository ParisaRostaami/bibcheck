from bibcheck.parser import parse_bib
from bibcheck.rules import duplicates
from bibcheck.text import normalize_doi, normalize_title


def run(text):
    return [(i.code, i.key) for i in duplicates.check(parse_bib(text))]


def test_normalize_title_ignores_case_braces_accents_and_punctuation():
    assert normalize_title(r"G{\"o}del's {MRI}: A~Study.") == normalize_title("Gödels MRI a study")


def test_normalize_doi_strips_url_and_prefix():
    assert normalize_doi("https://doi.org/10.1000/ABC") == "10.1000/abc"
    assert normalize_doi("doi: 10.1000/abc") == "10.1000/abc"


def test_duplicate_keys_exact_and_case():
    assert run("@misc{a, title={X}}\n@misc{a, title={Y}}") == [("D201", "a")]
    assert run("@misc{Smith20, title={X}}\n@misc{smith20, title={Y}}") == [("D201", "smith20")]


def test_duplicate_doi_reported_once_not_also_as_title():
    text = """
@article{a, title={Same}, doi={10.1/x}}
@article{b, title={Same}, doi={https://doi.org/10.1/X}}
"""
    assert run(text) == [("D202", "b")]


def test_duplicate_title_without_doi():
    text = "@misc{a, title={Deep Learning for {MRI}}}\n@misc{b, title={Deep learning for MRI.}}"
    assert run(text) == [("D203", "b")]


def test_distinct_entries_are_clean():
    assert run("@misc{a, title={One}}\n@misc{b, title={Two}}") == []
