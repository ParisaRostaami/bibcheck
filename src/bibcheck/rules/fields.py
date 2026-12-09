"""B1xx: required, empty and repeated fields; unknown entry types.

Required fields follow the standard BibTeX styles (btxdoc), with the BibLaTeX
convention that ``date`` satisfies ``year``. An alternative is written ``a|b``.
"""

from __future__ import annotations

from ..issues import Issue, Severity
from ..parser import Bibliography, Entry

REQUIRED: dict[str, list[str]] = {
    "article": ["author", "title", "journal|journaltitle", "year"],
    "book": ["author|editor", "title", "publisher", "year"],
    "booklet": ["title"],
    "inbook": ["author|editor", "title", "chapter|pages", "publisher", "year"],
    "incollection": ["author", "title", "booktitle", "publisher", "year"],
    "inproceedings": ["author", "title", "booktitle", "year"],
    "conference": ["author", "title", "booktitle", "year"],
    "manual": ["title"],
    "mastersthesis": ["author", "title", "school|institution", "year"],
    "phdthesis": ["author", "title", "school|institution", "year"],
    "thesis": ["author", "title", "type", "institution|school", "year"],
    "misc": [],
    "proceedings": ["title", "year"],
    "techreport": ["author", "title", "institution", "year"],
    "report": ["author", "title", "type", "institution", "year"],
    "unpublished": ["author", "title", "note"],
    "online": ["title", "url|doi|eprint", "year"],
    "electronic": ["title", "url|doi", "year"],
    "software": ["title", "year"],
    "dataset": ["title", "year"],
}

# alternatives that always count as each other
_EQUIVALENT = {"year": ("year", "date")}


def _present(entry: Entry, name: str) -> bool:
    for alt in _EQUIVALENT.get(name, (name,)):
        if entry.get(alt).strip():
            return True
    return False


def missing_fields(entry: Entry) -> list[str]:
    spec = REQUIRED.get(entry.type)
    if spec is None:
        return []
    return [req for req in spec if not any(_present(entry, a) for a in req.split("|"))]


def check(bib: Bibliography) -> list[Issue]:
    issues: list[Issue] = []
    for e in bib.entries:
        loc = {"source": e.source, "line": e.line, "key": e.key}
        if not e.key:
            issues.append(Issue("B104", Severity.ERROR, "entry has no citation key", **loc))
        if e.type not in REQUIRED:
            issues.append(
                Issue("B103", Severity.WARNING, f"unknown entry type @{e.type}", **loc)
            )
        for req in missing_fields(e):
            names = " or ".join(f"'{a}'" for a in req.split("|"))
            issues.append(
                Issue(
                    "B101",
                    Severity.ERROR,
                    f"missing required field {names} for @{e.type}",
                    **loc,
                )
            )
        for name, value in e.fields.items():
            if not value.strip():
                issues.append(Issue("B102", Severity.WARNING, f"field '{name}' is empty", **loc))
        for name in e.repeated:
            issues.append(
                Issue(
                    "B105",
                    Severity.WARNING,
                    f"field '{name}' appears more than once; BibTeX uses the first",
                    **loc,
                )
            )
    return issues
