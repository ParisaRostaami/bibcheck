"""Issue records produced by every rule."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Issue:
    code: str
    severity: Severity
    message: str
    source: str
    line: int
    key: str = ""

    def format(self) -> str:
        where = f"{self.source}:{self.line}"
        key = f" {self.key}:" if self.key else ""
        return f"{where}: {self.code} [{self.severity.value}]{key} {self.message}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["severity"] = self.severity.value
        return d


def sort_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda i: (i.source, i.line, i.code, i.key))
