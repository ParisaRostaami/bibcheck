"""Safe automatic fixes (``--fix``).

Only rewrites that cannot change meaning are applied, and only to values written
as a single braced or quoted literal (never to ``@string`` macros or ``#``
concatenations):

* F402: ``doi = {https://doi.org/10.1/x}`` -> ``doi = {10.1/x}``
* F403: ``pages = {10-20}`` or ``{10–20}`` -> ``pages = {10--20}``
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .parser import Bibliography
from .rules.formatting import _SINGLE_HYPHEN_RANGE
from .text import has_doi_prefix, normalize_doi

_DASH = re.compile(r"\s*(?:-|–|—)\s*")


@dataclass(frozen=True)
class Fix:
    code: str
    key: str
    line: int
    before: str
    after: str


def _fixed_value(name: str, value: str) -> tuple[str, str] | None:
    if name == "doi" and has_doi_prefix(value):
        return "F402", _strip_prefix(value)
    if name == "pages" and "--" not in value and _SINGLE_HYPHEN_RANGE.match(value):
        return "F403", _DASH.sub("--", value.strip(), count=1)
    return None


def _strip_prefix(doi: str) -> str:
    # keep the author's capitalisation of the DOI itself
    return doi.strip()[len(doi.strip()) - len(normalize_doi(doi)) :]


def fix_text(bib: Bibliography) -> tuple[str, list[Fix]]:
    text = bib.text
    edits: list[tuple[int, int, str, Fix]] = []
    for e in bib.entries:
        for name, (start, end) in e.spans.items():
            raw = text[start:end]
            if len(raw) < 2 or (raw[0], raw[-1]) not in {("{", "}"), ('"', '"')}:
                continue
            inner = raw[1:-1]
            if inner != e.fields.get(name):
                continue  # concatenation or macro: leave alone
            fixed = _fixed_value(name, inner)
            if fixed is None:
                continue
            code, new = fixed
            fix = Fix(code, e.key, e.line, inner, new)
            edits.append((start, end, raw[0] + new + raw[-1], fix))
    for start, end, replacement, _ in sorted(edits, key=lambda x: x[0], reverse=True):
        text = text[:start] + replacement + text[end:]
    return text, [f for *_, f in sorted(edits, key=lambda x: x[0])]
