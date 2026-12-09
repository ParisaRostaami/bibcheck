from bibcheck.parser import parse_bib
from bibcheck.rules.formatting import check_entry, unprotected_capitals


def codes(text, year=2026):
    (e,) = parse_bib(text).entries
    return sorted(i.code for i in check_entry(e, this_year=year))


def test_clean_entry():
    text = (
        "@article{a, author={Smith, J. and Doe, A.}, title={Deep {MRI} segmentation},"
        " pages={10--20}, year=2020, doi={10.1016/j.media.2020.101693}}"
    )
    assert codes(text) == []


def test_doi_as_url_and_invalid_doi():
    assert codes("@misc{a, doi={https://doi.org/10.1000/xyz}}") == ["F402"]
    assert codes("@misc{a, doi={not-a-doi}}") == ["F401"]


def test_url_repeating_doi():
    assert codes("@misc{a, doi={10.1000/xyz}, url={https://doi.org/10.1000/xyz}}") == ["F406"]


def test_single_hyphen_and_en_dash_pages():
    assert codes("@misc{a, pages={10-20}}") == ["F403"]
    assert codes("@misc{a, pages={10–20}}") == ["F403"]
    assert codes("@misc{a, pages={e1234}}") == []


def test_years():
    assert codes("@misc{a, year={2020a}}") == ["F404"]
    assert codes("@misc{a, year={2031}}") == ["F404"]
    assert codes("@misc{a, year={2027}}") == []


def test_unprotected_capitals():
    assert unprotected_capitals("Deep {MRI} and BERT for COVID-19 with \\LaTeX") == [
        "BERT",
        "COVID-19",
    ]
    assert unprotected_capitals("{Everything Protected By BERT}") == []
    assert "F405" in codes("@misc{a, title={Using GPT-4 in iOS apps}}")


def test_comma_separated_authors():
    assert codes("@misc{a, author={Smith, J., Doe, A., Lee, K.}}") == ["F407"]
    assert codes("@misc{a, author={Smith, J. and others}}") == []
