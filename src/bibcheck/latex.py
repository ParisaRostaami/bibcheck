"""Find citation keys used in LaTeX sources and compare them with the bibliography.

Recognises every ``\\...cite...`` command (``\\cite``, ``\\citep``, ``\\citet``,
``\\parencite``, ``\\textcite``, ``\\autocite``, ``\\footcite``, ``\\Citeauthor`` ...),
BibLaTeX multi-cite commands such as ``\\parencites[p.~2]{a}{b}``, and ``\\nocite``
(including ``\\nocite{*}``). Comments are ignored.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from pathlib import Path

from .issues import Issue, Severity
from .parser import Bibliography

_COMMENT = re.compile(r"(?<!\\)%[^\n]*")
_CITE_CMD = re.compile(r"\\([a-zA-Z]*[cC]ite[a-zA-Z]*|nocite)\*?")
_NOT_CITATIONS = {"citestyle", "DeclareCiteCommand", "DeclareMultiCiteCommand", "citesetup"}


@dataclass(frozen=True)
class Citation:
    key: str
    source: str
    line: int


@dataclass
class CitationScan:
    citations: list[Citation] = field(default_factory=list)
    nocite_all: bool = False

    def extend(self, other: CitationScan) -> None:
        self.citations.extend(other.citations)
        self.nocite_all |= other.nocite_all


def _skip_ws(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t\n":
        i += 1
    return i


def _group(text: str, i: int, open_: str, close: str) -> tuple[str, int] | None:
    """Read a balanced group starting at ``text[i] == open_``."""
    if i >= len(text) or text[i] != open_:
        return None
    depth, start = 0, i
    while i < len(text):
        if text[i] == open_:
            depth += 1
        elif text[i] == close:
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
        i += 1
    return None


def scan_tex(text: str, source: str = "<string>") -> CitationScan:
    text = _COMMENT.sub("", text)
    newlines = [i for i, ch in enumerate(text) if ch == "\n"]
    scan = CitationScan()
    for m in _CITE_CMD.finditer(text):
        name = m.group(1)
        if name in _NOT_CITATIONS:
            continue
        multi = name.endswith("cites")
        i = m.end()
        line = bisect.bisect_left(newlines, m.start()) + 1
        if multi:  # optional (pre)(post) note before the groups
            for _ in range(2):
                i = _skip_ws(text, i)
                g = _group(text, i, "(", ")")
                if g:
                    i = g[1]
        while True:
            for _ in range(2):  # up to two optional [..] arguments
                i = _skip_ws(text, i)
                g = _group(text, i, "[", "]")
                if g:
                    i = g[1]
            i = _skip_ws(text, i)
            g = _group(text, i, "{", "}")
            if not g:
                break
            body, i = g
            for key in (k.strip() for k in body.split(",")):
                if key == "*":
                    scan.nocite_all = True
                elif key:
                    scan.citations.append(Citation(key, source, line))
            if not multi:
                break
    return scan


def scan_paths(paths: list[str]) -> CitationScan:
    """Scan .tex files; directories are searched recursively."""
    scan = CitationScan()
    for p in paths:
        path = Path(p)
        files = sorted(path.rglob("*.tex")) if path.is_dir() else [path]
        for f in files:
            scan.extend(scan_tex(f.read_text(encoding="utf-8", errors="replace"), str(f)))
    return scan


def check(bibs: list[Bibliography], scan: CitationScan) -> list[Issue]:
    issues: list[Issue] = []
    defined = {e.key: e for b in bibs for e in b.entries if e.key}
    lower = {k.lower(): k for k in defined}
    used: set[str] = set()

    for c in scan.citations:
        if c.key in defined:
            used.add(c.key)
        elif c.key.lower() in lower:
            real = lower[c.key.lower()]
            used.add(real)
            issues.append(
                Issue(
                    "C303",
                    Severity.ERROR,
                    f"cited as '{c.key}' but defined as '{real}' (keys are case-sensitive)",
                    c.source,
                    c.line,
                    c.key,
                )
            )
        else:
            issues.append(
                Issue(
                    "C301",
                    Severity.ERROR,
                    "cited but not in any .bib file",
                    c.source,
                    c.line,
                    c.key,
                )
            )

    if not scan.nocite_all:
        for key, e in defined.items():
            if key not in used:
                issues.append(Issue("C302", Severity.WARNING, "never cited", e.source, e.line, key))
    return issues
