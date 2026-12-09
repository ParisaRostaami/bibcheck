from bibcheck.parser import parse_bib


def test_basic_entry():
    bib = parse_bib(
        """
@article{smith2020,
  author = {Smith, Jane and Doe, John},
  title  = {Deep {MRI} Segmentation},
  journal = "Medical Image Analysis",
  year = 2020,
}
"""
    )
    assert not bib.errors
    (e,) = bib.entries
    assert e.type == "article"
    assert e.key == "smith2020"
    assert e.line == 2
    assert e.fields["title"] == "Deep {MRI} Segmentation"
    assert e.fields["journal"] == "Medical Image Analysis"
    assert e.fields["year"] == "2020"


def test_string_macros_and_concatenation():
    bib = parse_bib(
        """
@string{mia = "Medical Image Analysis"}
@article{a, journal = mia # " (special issue)", month = jan, year = 2021}
"""
    )
    (e,) = bib.entries
    assert e.fields["journal"] == "Medical Image Analysis (special issue)"
    assert e.fields["month"] == "January"


def test_parentheses_delimiters_and_comments():
    bib = parse_bib(
        """
@comment{ this {is} ignored }
@preamble{ "\\newcommand{\\noop}[1]{}" }
@book(knuth1984, title = {The {\\TeX}book}, author = {Knuth, Donald}, year = {1984})
"""
    )
    assert not bib.errors
    (e,) = bib.entries
    assert e.type == "book" and e.key == "knuth1984"
    assert e.fields["title"] == "The {\\TeX}book"


def test_spans_point_at_raw_values():
    text = "@misc{k, note = {hello}, year = 1999}"
    bib = parse_bib(text)
    e = bib.entries[0]
    s, t = e.spans["note"]
    assert text[s:t] == "{hello}"
    s, t = e.spans["year"]
    assert text[s:t] == "1999"


def test_repeated_field_keeps_first_value():
    bib = parse_bib("@misc{k, title = {First}, title = {Second}}")
    e = bib.entries[0]
    assert e.fields["title"] == "First"
    assert e.repeated == ["title"]


def test_malformed_entry_is_reported_and_parsing_recovers():
    bib = parse_bib(
        """
@article{broken, title = {Unclosed
@article{ok, title = {Fine}, year = 2020}
"""
    )
    assert len(bib.errors) == 1
    assert bib.errors[0].line == 2
    assert [e.key for e in bib.entries] == ["ok"]


def test_trailing_comma_and_empty_entry():
    bib = parse_bib("@misc{a,}\n@misc{b}")
    assert [e.key for e in bib.entries] == ["a", "b"]
    assert not bib.errors


def test_quoted_value_with_braced_quote():
    bib = parse_bib('@misc{k, title = "G{\\"o}del and {"}quotes{"}"}')
    assert not bib.errors
    assert bib.entries[0].fields["title"] == 'G{\\"o}del and {"}quotes{"}'
