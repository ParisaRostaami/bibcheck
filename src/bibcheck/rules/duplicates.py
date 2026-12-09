"""D2xx: duplicate keys, DOIs and titles."""

from __future__ import annotations

from collections import defaultdict

from ..issues import Issue, Severity
from ..parser import Bibliography, Entry
from ..text import normalize_doi, normalize_title


def _first_seen(entries: list[Entry]) -> str:
    first = entries[0]
    return f"{first.key} (line {first.line})"


def check(bib: Bibliography) -> list[Issue]:
    issues: list[Issue] = []

    by_key: dict[str, list[Entry]] = defaultdict(list)
    by_doi: dict[str, list[Entry]] = defaultdict(list)
    by_title: dict[str, list[Entry]] = defaultdict(list)
    for e in bib.entries:
        if e.key:
            by_key[e.key.lower()].append(e)
        if doi := normalize_doi(e.get("doi")):
            by_doi[doi].append(e)
        if title := normalize_title(e.get("title")):
            by_title[title].append(e)

    for group in by_key.values():
        for e in group[1:]:
            same_case = e.key == group[0].key
            msg = (
                f"duplicate key; first defined at line {group[0].line}"
                if same_case
                else f"key differs only in case from {_first_seen(group)}"
            )
            issues.append(Issue("D201", Severity.ERROR, msg, e.source, e.line, e.key))

    flagged_pairs: set[tuple[str, str]] = set()
    for doi, group in by_doi.items():
        for e in group[1:]:
            if e.key.lower() == group[0].key.lower():
                continue  # already reported as D201
            flagged_pairs.add((group[0].key, e.key))
            issues.append(
                Issue(
                    "D202",
                    Severity.WARNING,
                    f"same DOI {doi} as {_first_seen(group)}",
                    e.source,
                    e.line,
                    e.key,
                )
            )

    for group in by_title.values():
        for e in group[1:]:
            if e.key.lower() == group[0].key.lower() or (group[0].key, e.key) in flagged_pairs:
                continue
            issues.append(
                Issue(
                    "D203",
                    Severity.WARNING,
                    f"same title as {_first_seen(group)}; possible duplicate",
                    e.source,
                    e.line,
                    e.key,
                )
            )
    return issues
