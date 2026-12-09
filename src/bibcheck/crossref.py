"""O5xx: verify DOIs online against the Crossref REST API (opt-in with ``--online``).

For each DOI: ``/works/{doi}`` gives the registered title, which is compared with
the .bib title. If Crossref does not hold the record, ``/works/{doi}/agency``
tells whether another agency (DataCite for arXiv and Zenodo, mEDRA, ...) does;
only a DOI no agency knows is reported as missing. Results are cached on disk.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from difflib import SequenceMatcher
from pathlib import Path

from . import __version__
from .issues import Issue, Severity
from .parser import Bibliography
from .text import normalize_doi, normalize_title

API = "https://api.crossref.org/works/"
TITLE_SIMILARITY = 0.85

# returns (status, payload): status 200/404, payload parsed JSON or None
Getter = Callable[[str], tuple[int, dict | None]]


def http_get(url: str, mailto: str | None = None, timeout: float = 15) -> tuple[int, dict | None]:
    agent = f"bibcheck/{__version__} (https://github.com/ParisaRostaami/bibcheck"
    agent += f"; mailto:{mailto})" if mailto else ")"
    req = urllib.request.Request(url, headers={"User-Agent": agent})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return 404, None
        raise


def _cache_path() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "bibcheck" / "crossref.json"


class Lookup:
    """DOI -> {"agency": str | None, "title": str | None}, cached between runs."""

    def __init__(self, get: Getter, cache_file: Path | None = None):
        self.get = get
        self.cache_file = cache_file
        self.cache: dict[str, dict] = {}
        if cache_file and cache_file.is_file():
            try:
                self.cache = json.loads(cache_file.read_text())
            except (OSError, json.JSONDecodeError):
                self.cache = {}

    def __call__(self, doi: str) -> dict:
        if doi in self.cache:
            return self.cache[doi]
        quoted = urllib.parse.quote(doi, safe="/")
        status, data = self.get(API + quoted)
        if status == 200 and data:
            titles = data.get("message", {}).get("title") or []
            record = {"agency": "crossref", "title": titles[0] if titles else None}
        else:
            status, data = self.get(API + quoted + "/agency")
            agency = data.get("message", {}).get("agency", {}).get("label") if data else None
            record = {"agency": agency, "title": None}
        self.cache[doi] = record
        return record

    def save(self) -> None:
        if self.cache_file:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            self.cache_file.write_text(json.dumps(self.cache, indent=1, sort_keys=True))


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize_title(a), normalize_title(b)).ratio()


def check(bibs: list[Bibliography], lookup: Callable[[str], dict]) -> list[Issue]:
    issues: list[Issue] = []
    for bib in bibs:
        for e in bib.entries:
            doi = normalize_doi(e.get("doi"))
            if not doi:
                continue
            try:
                rec = lookup(doi)
            except (OSError, ValueError) as exc:
                msg = f"could not look up DOI {doi}: {exc}"
                issues.append(Issue("O503", Severity.WARNING, msg, e.source, e.line, e.key))
                continue
            if not rec.get("agency"):
                msg = f"DOI {doi} is not registered with any DOI agency"
                issues.append(Issue("O501", Severity.ERROR, msg, e.source, e.line, e.key))
                continue
            registered = rec.get("title")
            mine = e.get("title")
            if registered and mine and title_similarity(registered, mine) < TITLE_SIMILARITY:
                msg = f"title differs from the DOI's registered title: '{registered}'"
                issues.append(Issue("O502", Severity.WARNING, msg, e.source, e.line, e.key))
    return issues


def default_lookup(mailto: str | None = None, use_cache: bool = True) -> Lookup:
    return Lookup(lambda url: http_get(url, mailto), _cache_path() if use_cache else None)
