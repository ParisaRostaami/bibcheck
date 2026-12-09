from bibcheck import latex
from bibcheck.parser import parse_bib

TEX = r"""
\documentclass{article}
\begin{document}
Prior work \citep[see][p.~4]{smith2020, doe2019} and \citet{lee2021}.
% \cite{commented_out}
50\% of cases \parencites(see)()[p.~2]{wang2022}[ch.~3]{kim2023}.
\Textcite{Smith2020}
\citestyle{authoryear}
\end{document}
"""


def keys(scan):
    return [(c.key, c.line) for c in scan.citations]


def test_scan_finds_all_citation_forms_and_skips_comments():
    scan = latex.scan_tex(TEX, "paper.tex")
    assert keys(scan) == [
        ("smith2020", 4),
        ("doe2019", 4),
        ("lee2021", 4),
        ("wang2022", 6),
        ("kim2023", 6),
        ("Smith2020", 7),
    ]
    assert not scan.nocite_all


def test_nocite_star():
    assert latex.scan_tex(r"\nocite{*}").nocite_all


def test_check_undefined_unused_and_case_mismatch():
    bib = parse_bib(
        """
@misc{smith2020, title={A}}
@misc{doe2019, title={B}}
@misc{unused2018, title={C}}
"""
    )
    scan = latex.scan_tex(r"\cite{smith2020,Doe2019,ghost}")
    got = sorted((i.code, i.key) for i in latex.check([bib], scan))
    assert got == [("C301", "ghost"), ("C302", "unused2018"), ("C303", "Doe2019")]


def test_nocite_star_suppresses_unused():
    bib = parse_bib("@misc{a, title={A}}")
    scan = latex.scan_tex(r"\nocite{*}")
    assert latex.check([bib], scan) == []


def test_scan_paths_recurses(tmp_path):
    (tmp_path / "sec").mkdir()
    (tmp_path / "main.tex").write_text(r"\cite{a}")
    (tmp_path / "sec" / "intro.tex").write_text(r"\cite{b}")
    scan = latex.scan_paths([str(tmp_path)])
    assert sorted(c.key for c in scan.citations) == ["a", "b"]
