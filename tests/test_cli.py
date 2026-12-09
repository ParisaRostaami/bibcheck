import json

import pytest

from bibcheck.cli import main

BIB = """
@article{smith2020,
  author = {Smith, Jane and Doe, John},
  title = {Deep {MRI} segmentation},
  journal = {Medical Image Analysis},
  year = 2020,
  pages = {1-10},
}
@article{lee2021, author = {Lee, K.}, title = {Untitled}}
"""


@pytest.fixture
def project(tmp_path, monkeypatch):
    (tmp_path / "refs.bib").write_text(BIB)
    (tmp_path / "paper.tex").write_text(r"\cite{smith2020} and \cite{ghost}")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_text_output_and_exit_code(project, capsys):
    code = main(["refs.bib", "--tex", "paper.tex"])
    out = capsys.readouterr().out
    assert code == 1
    assert "refs.bib:2: F403 [warning] smith2020:" in out
    assert "B101 [error] lee2021: missing required field 'journal'" in out
    assert "paper.tex:1: C301 [error] ghost:" in out
    assert out.strip().endswith("in 2 entries")


def test_json_output(project, capsys):
    main(["--format", "json", "--select", "F"])
    data = json.loads(capsys.readouterr().out)
    assert [i["code"] for i in data["issues"]] == ["F403"]
    assert data["summary"] == {"entries": 2, "errors": 0, "warnings": 1}


def test_ignore_and_strict(project, capsys):
    assert main(["--ignore", "B,C,F"]) == 0
    assert main(["--select", "F403"]) == 0
    assert main(["--select", "F403", "--strict"]) == 1


def test_config_from_pyproject(project, capsys):
    (project / "pyproject.toml").write_text(
        '[tool.bibcheck]\nbib = ["refs.bib"]\ntex = ["paper.tex"]\nignore = ["B", "F"]\n'
    )
    assert main([]) == 1
    out = capsys.readouterr().out
    assert "C301" in out and "B101" not in out


def test_unknown_config_key(project, capsys):
    (project / "pyproject.toml").write_text("[tool.bibcheck]\nignroe = []\n")
    assert main([]) == 2
    assert "unknown [tool.bibcheck] keys: ignroe" in capsys.readouterr().err


def test_missing_file(project, capsys):
    assert main(["nope.bib"]) == 2
