from bibcheck.parser import parse_bib
from bibcheck.rules import fields


def codes(text):
    return sorted(i.code for i in fields.check(parse_bib(text)))


def test_complete_article_is_clean():
    assert codes("@article{a, author={A}, title={T}, journal={J}, year=2020}") == []


def test_missing_journal_and_year():
    issues = fields.check(parse_bib("@article{a, author={A}, title={T}}"))
    msgs = [i.message for i in issues]
    assert any("'journal' or 'journaltitle'" in m for m in msgs)
    assert any("'year'" in m for m in msgs)
    assert all(i.code == "B101" for i in issues)


def test_date_satisfies_year_and_editor_satisfies_author():
    assert codes("@book{b, editor={E}, title={T}, publisher={P}, date={2020-01}}") == []


def test_empty_field_unknown_type_repeated_field():
    assert codes("@misc{m, note = {}}") == ["B102"]
    assert codes("@poster{p, title={T}}") == ["B103"]
    assert codes("@misc{m, title={A}, title={B}}") == ["B105"]


def test_missing_key():
    assert "B104" in codes("@misc{, title={T}}")
