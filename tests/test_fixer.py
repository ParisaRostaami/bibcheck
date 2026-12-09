from bibcheck.cli import main
from bibcheck.fixer import fix_text
from bibcheck.parser import parse_bib

BIB = """@string{p = "1-2"}
@article{a,
  doi = {https://doi.org/10.1016/J.MEDIA.2020.101693},
  pages = "10–20",
}
@article{b, pages = p, doi = "doi: 10.1/x" # ""}
@article{c, pages = {e123}, doi = {10.1/ok}}
"""


def test_fixes_only_safe_literal_values():
    text, fixes = fix_text(parse_bib(BIB))
    assert [(f.code, f.key) for f in fixes] == [("F402", "a"), ("F403", "a")]
    assert "doi = {10.1016/J.MEDIA.2020.101693}" in text
    assert 'pages = "10--20"' in text
    # macro and concatenation untouched
    assert '@article{b, pages = p, doi = "doi: 10.1/x" # ""}' in text


def test_fixed_text_reparses_cleanly():
    text, _ = fix_text(parse_bib(BIB))
    e = parse_bib(text).entries[0]
    assert e.fields["doi"] == "10.1016/J.MEDIA.2020.101693"


def test_cli_fix_rewrites_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "refs.bib").write_text("@misc{a, title={T}, pages={1-2}, year=2020}\n")
    assert main(["refs.bib", "--fix"]) == 0
    assert (tmp_path / "refs.bib").read_text() == "@misc{a, title={T}, pages={1--2}, year=2020}\n"
    out = capsys.readouterr().out
    assert "fixed 1 issue(s) in refs.bib" in out
    assert "F403" not in out.split("fixed")[1]


def test_fix_preserves_windows_line_endings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "w.bib").write_bytes(
        b"@misc{a,\r\n  title={T},\r\n  pages={1-2},\r\n  year=2020}\r\n"
    )
    main(["w.bib", "--fix"])
    assert (tmp_path / "w.bib").read_bytes() == (
        b"@misc{a,\r\n  title={T},\r\n  pages={1--2},\r\n  year=2020}\r\n"
    )
