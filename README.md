# bibcheck

[![CI](https://github.com/ParisaRostaami/bibcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/ParisaRostaami/bibcheck/actions/workflows/ci.yml)

A linter for BibTeX files and the LaTeX that cites them. It catches the problems that
usually show up only in the compiled PDF: a reference typeset as "Mri" or "Covid-19",
a DOI that points to a different paper, a page range with the wrong dash, or a `\cite`
key that renders as **[?]**.

It has no dependencies beyond the Python standard library.

Running it on the files in [`examples/`](examples/):

```console
$ bibcheck refs.bib --tex paper.tex
paper.tex:3: C301 [error] radford2019: cited but not in any .bib file
refs.bib:1: B101 [error] ronneberger2015: missing required field 'journal' or 'journaltitle' for @article
refs.bib:1: F402 [warning] ronneberger2015: write the bare DOI '10.1007/978-3-319-24574-4_28', not a URL
refs.bib:1: F403 [warning] ronneberger2015: page range '234-241' should use '--'
refs.bib:1: F405 [warning] ronneberger2015: title capitals not protected by braces: U-Net (e.g. {U-Net})
refs.bib:18: F407 [warning] lecun2015: authors look comma-separated; BibTeX separates people with 'and'
refs.bib:26: C302 [warning] LeCun2015b: never cited
refs.bib:26: D203 [warning] LeCun2015b: same title as lecun2015 (line 18); possible duplicate
2 error(s), 6 warning(s) in 4 entries
```

(The U-Net paper is a conference paper filed as `@article`, which is why `journal` is missing.)

## Install

```bash
pip install git+https://github.com/ParisaRostaami/bibcheck
```

Python 3.11 or newer.

## Use

```bash
bibcheck                          # every *.bib in the current folder
bibcheck refs.bib --tex paper/    # also cross-check \cite keys in all .tex files under paper/
bibcheck --fix                    # rewrite DOI URLs and page dashes in place
bibcheck --online                 # check DOIs and titles against Crossref
bibcheck --ignore F405,C302       # skip codes or whole prefixes
bibcheck --select B,D --strict    # only these rules; fail on warnings too
bibcheck --format json            # machine-readable output
```

Exit status is 0 when there are no errors, 1 when there are errors (or any warning with
`--strict`), and 2 for usage problems such as a missing file.

### Configuration

Settings can live in `pyproject.toml` next to the paper:

```toml
[tool.bibcheck]
bib = ["refs.bib"]
tex = ["paper/"]
ignore = ["F405"]
strict = false
mailto = "you@university.edu"   # optional, for Crossref's polite pool
```

Command-line options override the file. Unknown keys are an error, so a typo such as
`ignroe` doesn't silently do nothing.

### pre-commit

```yaml
repos:
  - repo: https://github.com/ParisaRostaami/bibcheck
    rev: main
    hooks:
      - id: bibcheck
```

## Rules

| Code | Severity | What it catches |
|------|----------|-----------------|
| E001 | error | BibTeX syntax error (parsing continues at the next entry) |
| B101 | error | required field missing for the entry type (`date` counts as `year`) |
| B102 | warning | empty field |
| B103 | warning | unknown entry type |
| B104 | error | entry without a key |
| B105 | warning | field repeated in one entry (BibTeX keeps the first) |
| D201 | error | duplicate key, including keys that differ only in case |
| D202 | warning | two entries with the same DOI |
| D203 | warning | two entries with the same title (ignoring case, braces, accents, punctuation) |
| C301 | error | key cited in LaTeX but missing from the .bib files |
| C302 | warning | entry never cited (off when the document uses `\nocite{*}`) |
| C303 | error | key cited with different capitalisation from its definition |
| F401 | error | malformed DOI |
| F402 | warning | DOI written as a URL or with `doi:` (fixable) |
| F403 | warning | page range with `-` or an en dash instead of `--` (fixable) |
| F404 | warning | year not four digits or implausible |
| F405 | warning | capitals outside braces that styles will lower-case (`BERT`, `COVID-19`, `iOS`) |
| F406 | warning | `url` that only repeats the DOI |
| F407 | warning | authors separated by commas instead of `and` |
| O501 | error | DOI not registered with any DOI agency (`--online`) |
| O502 | warning | title differs from the DOI's registered title (`--online`) |
| O503 | warning | online lookup failed (`--online`) |

Citation commands recognised: every `\…cite…` command (`\cite`, `\citep`, `\citet`,
`\parencite`, `\textcite`, `\autocite`, `\footcite`, capitalised forms), BibLaTeX
multi-cites such as `\parencites[p.~2]{a}[ch.~3]{b}`, and `\nocite`.

## How it works

- `parser.py` is a small BibTeX parser. It records the line and character span of
  every value, which is what lets `--fix` edit a single value and leave the rest of the
  file byte-for-byte identical (Windows line endings included).
- Each rule module (`rules/fields.py`, `rules/duplicates.py`, `rules/formatting.py`,
  `latex.py`, `crossref.py`) returns a list of `Issue`s; `lint.py` runs them and applies
  `--select` / `--ignore`.
- `--online` asks Crossref for each DOI. When Crossref doesn't hold a record it asks
  which agency does, so arXiv and Zenodo DOIs (DataCite) are not reported as missing.
  Answers are cached in `~/.cache/bibcheck/crossref.json`.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src tests && ruff format --check src tests
```

## License

MIT
