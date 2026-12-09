"""A small, dependency-free BibTeX parser.

It understands the parts of the format that real bibliographies use:
``@string`` macros, ``#`` concatenation, braced and quoted values, bare numbers,
``@comment`` and ``@preamble`` blocks, and both ``{}`` and ``()`` entry delimiters.
Every entry remembers the line it starts on and the character span of each field
value, so that rules can point at exact locations and ``--fix`` can rewrite them.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field

MONTH_MACROS = {
    "jan": "January", "feb": "February", "mar": "March", "apr": "April",
    "may": "May", "jun": "June", "jul": "July", "aug": "August",
    "sep": "September", "oct": "October", "nov": "November", "dec": "December",
}

_IDENT = re.compile(r"[^\s\"#%'(),={}]+")
_WS = re.compile(r"\s*")


@dataclass
class Entry:
    type: str
    key: str
    fields: dict[str, str]
    line: int
    source: str = "<string>"
    # (start, end) character offsets of each field's raw value in the source text
    spans: dict[str, tuple[int, int]] = field(default_factory=dict)
    # field names that appear more than once in the entry (BibTeX keeps the first)
    repeated: list[str] = field(default_factory=list)

    def get(self, name: str, default: str = "") -> str:
        return self.fields.get(name, default)


@dataclass
class ParseError:
    message: str
    line: int
    source: str = "<string>"


@dataclass
class Bibliography:
    entries: list[Entry]
    strings: dict[str, str]
    errors: list[ParseError]
    source: str = "<string>"
    text: str = ""


class _Fail(Exception):
    def __init__(self, message: str, pos: int):
        super().__init__(message)
        self.pos = pos


class _Parser:
    def __init__(self, text: str, source: str):
        self.text = text
        self.source = source
        self.pos = 0
        self.strings: dict[str, str] = dict(MONTH_MACROS)
        self._newlines = [i for i, ch in enumerate(text) if ch == "\n"]

    # -- helpers ---------------------------------------------------------
    def line_of(self, pos: int) -> int:
        return bisect.bisect_left(self._newlines, pos) + 1

    def skip_ws(self) -> None:
        self.pos = _WS.match(self.text, self.pos).end()

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def expect(self, chars: str) -> str:
        self.skip_ws()
        ch = self.peek()
        if not ch or ch not in chars:
            found = repr(ch) if ch else "end of file"
            raise _Fail(f"expected one of {chars!r}, found {found}", self.pos)
        self.pos += 1
        return ch

    def ident(self) -> str:
        self.skip_ws()
        m = _IDENT.match(self.text, self.pos)
        if not m:
            raise _Fail("expected a name", self.pos)
        self.pos = m.end()
        return m.group(0)

    def braced(self) -> str:
        """Consume a ``{...}`` group starting at self.pos; return its inside."""
        assert self.text[self.pos] == "{"
        depth, start = 0, self.pos
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    return self.text[start + 1 : self.pos - 1]
            self.pos += 1
        raise _Fail("unbalanced braces", start)

    def quoted(self) -> str:
        assert self.text[self.pos] == '"'
        start = self.pos
        self.pos += 1
        depth = 0
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif ch == '"' and depth == 0:
                self.pos += 1
                return self.text[start + 1 : self.pos - 1]
            self.pos += 1
        raise _Fail("unterminated quoted value", start)

    def value(self) -> tuple[str, int, int]:
        """Parse ``part # part # ...``; return (expanded value, start, end)."""
        self.skip_ws()
        start = self.pos
        parts: list[str] = []
        while True:
            self.skip_ws()
            ch = self.peek()
            if ch == "{":
                parts.append(self.braced())
            elif ch == '"':
                parts.append(self.quoted())
            elif ch.isdigit():
                m = re.compile(r"\d+").match(self.text, self.pos)
                self.pos = m.end()
                parts.append(m.group(0))
            elif ch:
                name = self.ident()
                parts.append(self.strings.get(name.lower(), name))
            else:
                raise _Fail("expected a value", self.pos)
            end = self.pos
            self.skip_ws()
            if self.peek() == "#":
                self.pos += 1
                continue
            return "".join(parts), start, end

    # -- blocks ----------------------------------------------------------
    def skip_block(self) -> None:
        self.skip_ws()
        ch = self.peek()
        if ch == "{":
            self.braced()
        elif ch == "(":
            depth = 0
            start = self.pos
            while self.pos < len(self.text):
                c = self.text[self.pos]
                depth += c == "("
                depth -= c == ")"
                self.pos += 1
                if depth == 0:
                    return
            raise _Fail("unbalanced parentheses", start)

    def string_block(self) -> None:
        close = "}" if self.expect("{(") == "{" else ")"
        name = self.ident()
        self.expect("=")
        val, _, _ = self.value()
        self.strings[name.lower()] = val
        self.expect(close)

    def entry(self, etype: str, at_pos: int) -> Entry:
        close = "}" if self.expect("{(") == "{" else ")"
        self.skip_ws()
        m = re.compile(r"[^,\s}]*").match(self.text, self.pos)
        key = m.group(0)
        self.pos = m.end()
        fields: dict[str, str] = {}
        spans: dict[str, tuple[int, int]] = {}
        entry = Entry(etype, key, fields, self.line_of(at_pos), self.source, spans)
        self.skip_ws()
        if self.peek() == close:
            self.pos += 1
            return entry
        self.expect(",")
        while True:
            self.skip_ws()
            if self.peek() == close:
                self.pos += 1
                return entry
            name = self.ident().lower()
            self.expect("=")
            val, s, e = self.value()
            if name in fields:
                entry.repeated.append(name)  # BibTeX keeps the first value
            else:
                fields[name] = val
                spans[name] = (s, e)
            sep = self.expect("," + close)
            if sep == close:
                return entry

    def parse(self) -> Bibliography:
        entries: list[Entry] = []
        errors: list[ParseError] = []
        while True:
            at = self.text.find("@", self.pos)
            if at < 0:
                break
            self.pos = at + 1
            try:
                kind = self.ident().lower()
                if kind == "comment":
                    self.skip_block()
                elif kind == "preamble":
                    self.skip_block()
                elif kind == "string":
                    self.string_block()
                else:
                    entries.append(self.entry(kind, at))
            except _Fail as exc:
                errors.append(ParseError(str(exc), self.line_of(exc.pos), self.source))
                # resynchronise at the next '@' that starts a line
                nxt = re.compile(r"\n\s*@").search(self.text, at + 1)
                self.pos = nxt.start() + 1 if nxt else len(self.text)
        return Bibliography(entries, self.strings, errors, self.source, self.text)


def parse_bib(text: str, source: str = "<string>") -> Bibliography:
    """Parse BibTeX ``text``. Never raises on malformed input; see ``.errors``.

    Like BibTeX, a backslash does not escape braces or quotes: braces must balance.
    """
    return _Parser(text, source).parse()


def parse_file(path: str) -> Bibliography:
    with open(path, encoding="utf-8-sig") as fh:
        return parse_bib(fh.read(), source=path)
