"""Run every rule over a set of .bib files and optional LaTeX sources."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from . import latex
from .issues import Issue, Severity, sort_issues
from .parser import Bibliography, parse_file
from .rules import duplicates, fields, formatting


@dataclass
class Result:
    bibs: list[Bibliography]
    issues: list[Issue]

    @property
    def errors(self) -> int:
        return sum(i.severity is Severity.ERROR for i in self.issues)

    @property
    def warnings(self) -> int:
        return sum(i.severity is Severity.WARNING for i in self.issues)

    @property
    def n_entries(self) -> int:
        return sum(len(b.entries) for b in self.bibs)


def _matches(code: str, patterns: Iterable[str]) -> bool:
    return any(code.startswith(p) for p in patterns)


def filter_issues(issues: list[Issue], select=(), ignore=()) -> list[Issue]:
    select, ignore = [s.upper() for s in select], [s.upper() for s in ignore]
    out = [i for i in issues if not select or _matches(i.code, select)]
    return [i for i in out if not _matches(i.code, ignore)]


def lint_bibs(bibs: list[Bibliography], tex_paths=(), select=(), ignore=()) -> Result:
    issues: list[Issue] = []
    combined_entries = []
    for bib in bibs:
        issues += [
            Issue("E001", Severity.ERROR, f"parse error: {err.message}", err.source, err.line)
            for err in bib.errors
        ]
        issues += fields.check(bib)
        issues += formatting.check(bib)
        combined_entries += bib.entries
    # duplicates are checked across all files together
    merged = Bibliography(combined_entries, {}, [], "<all>")
    issues += duplicates.check(merged)
    if tex_paths:
        issues += latex.check(bibs, latex.scan_paths(list(tex_paths)))
    return Result(bibs, sort_issues(filter_issues(issues, select, ignore)))


def lint_paths(bib_paths, tex_paths=(), select=(), ignore=()) -> Result:
    return lint_bibs([parse_file(p) for p in bib_paths], tex_paths, select, ignore)
