"""F4xx: field formatting problems that change how references are typeset."""

from __future__ import annotations

import datetime as _dt
import re

from ..issues import Issue, Severity
from ..parser import Bibliography, Entry
from ..text import has_doi_prefix, normalize_doi

_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_SINGLE_HYPHEN_RANGE = re.compile(r"^\s*\w*\d+\s*(?:-|–|—)\s*\w*\d+\s*$")
_WORD = re.compile(r"\\?[A-Za-z][A-Za-z0-9'-]*")


def unprotected_capitals(title: str) -> list[str]:
    """Words with 2+ capitals outside braces. Bibliography styles lower-case them."""
    depth, segs, cur = 0, [], []
    for ch in title:
        if ch == "{":
            if depth == 0 and cur:
                segs.append("".join(cur))
                cur = []
            depth += 1
        elif ch == "}":
            depth = max(depth - 1, 0)
        elif depth == 0:
            cur.append(ch)
    if cur:
        segs.append("".join(cur))
    words: list[str] = []
    for seg in segs:
        for w in _WORD.findall(seg):
            if not w.startswith("\\") and sum(c.isupper() for c in w) >= 2 and w not in words:
                words.append(w)
    return words


def _issue(code: str, sev: Severity, msg: str, e: Entry) -> Issue:
    return Issue(code, sev, msg, e.source, e.line, e.key)


def check_entry(e: Entry, this_year: int | None = None) -> list[Issue]:
    this_year = this_year or _dt.datetime.now(_dt.UTC).year
    out: list[Issue] = []

    doi_raw = e.get("doi").strip()
    if doi_raw:
        doi = normalize_doi(doi_raw)
        if has_doi_prefix(doi_raw):
            out.append(
                _issue("F402", Severity.WARNING, f"write the bare DOI '{doi}', not a URL", e)
            )
        if not _DOI.match(doi):
            out.append(_issue("F401", Severity.ERROR, f"'{doi_raw}' is not a valid DOI", e))
        url = e.get("url").strip().lower()
        if url and normalize_doi(url) == doi and url != doi:
            out.append(_issue("F406", Severity.WARNING, "url only repeats the DOI", e))

    pages = e.get("pages")
    if pages and "--" not in pages and _SINGLE_HYPHEN_RANGE.match(pages):
        out.append(_issue("F403", Severity.WARNING, f"page range '{pages}' should use '--'", e))

    year = e.get("year").strip()
    if year:
        if not re.fullmatch(r"\d{4}", year):
            out.append(_issue("F404", Severity.WARNING, f"year '{year}' is not four digits", e))
        elif not 1450 <= int(year) <= this_year + 1:
            out.append(_issue("F404", Severity.WARNING, f"year {year} looks implausible", e))

    words = unprotected_capitals(e.get("title"))
    if words:
        shown = ", ".join(words[:5]) + (" ..." if len(words) > 5 else "")
        out.append(
            _issue(
                "F405",
                Severity.WARNING,
                f"title capitals not protected by braces: {shown} (e.g. {{{words[0]}}})",
                e,
            )
        )

    for name in ("author", "editor"):
        people = " ".join(e.get(name).split())
        if people and " and " not in people.lower() and people.count(",") >= 2:
            out.append(
                _issue(
                    "F407",
                    Severity.WARNING,
                    f"{name}s look comma-separated; BibTeX separates people with 'and'",
                    e,
                )
            )
    return out


def check(bib: Bibliography) -> list[Issue]:
    return [i for e in bib.entries for i in check_entry(e)]
