"""Text normalisation helpers shared by several rules."""

from __future__ import annotations

import re
import unicodedata

_DOI_PREFIX = re.compile(r"^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
_LATEX_CMD = re.compile(r"\\[a-zA-Z]+\*?|\\.")


def strip_latex(s: str) -> str:
    """Drop LaTeX commands and braces, keeping the text they wrap."""
    s = _LATEX_CMD.sub("", s)
    return s.replace("{", "").replace("}", "").replace("~", " ")


def normalize_title(title: str) -> str:
    """Lower-case, accent-free, punctuation-free form used to spot duplicates."""
    s = strip_latex(title)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"['\u2019`]", "", s)  # "Gödel's" and "Gödels" should match
    s = re.sub(r"[^0-9a-zA-Z]+", " ", s).lower()
    return " ".join(s.split())


def normalize_doi(doi: str) -> str:
    return _DOI_PREFIX.sub("", doi).strip().lower()


def has_doi_prefix(doi: str) -> bool:
    return bool(_DOI_PREFIX.match(doi))
