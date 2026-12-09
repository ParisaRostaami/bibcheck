"""Read ``[tool.bibcheck]`` from a pyproject.toml.

Example::

    [tool.bibcheck]
    bib = ["refs.bib"]
    tex = ["paper/"]
    ignore = ["F405", "C302"]
"""

from __future__ import annotations

import tomllib
from pathlib import Path

KNOWN_KEYS = {"bib", "tex", "select", "ignore", "strict", "mailto"}


def load(start: str | Path = ".") -> dict:
    path = Path(start).resolve()
    for folder in (path, *path.parents):
        candidate = folder / "pyproject.toml"
        if candidate.is_file():
            with open(candidate, "rb") as fh:
                data = tomllib.load(fh)
            cfg = data.get("tool", {}).get("bibcheck", {})
            unknown = set(cfg) - KNOWN_KEYS
            if unknown:
                raise ValueError(f"unknown [tool.bibcheck] keys: {', '.join(sorted(unknown))}")
            return cfg
    return {}
