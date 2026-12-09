"""Command-line interface: ``bibcheck refs.bib --tex paper/``."""

from __future__ import annotations

import argparse
import glob
import json
import sys

from . import __version__, config, crossref, fixer, parser
from .issues import sort_issues
from .lint import filter_issues, lint_paths


def _codes(value: str) -> list[str]:
    return [c.strip() for c in value.split(",") if c.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bibcheck",
        description="Lint BibTeX files and the LaTeX that cites them.",
    )
    p.add_argument("bib", nargs="*", help=".bib files (default: *.bib in this folder)")
    p.add_argument(
        "--tex",
        action="append",
        default=[],
        metavar="PATH",
        help=".tex file or folder to cross-check citations against (repeatable)",
    )
    p.add_argument(
        "--select", type=_codes, default=None, help="only these codes/prefixes, e.g. B,F401"
    )
    p.add_argument(
        "--ignore", type=_codes, default=None, help="skip these codes/prefixes, e.g. F405"
    )
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    p.add_argument(
        "--online",
        action="store_true",
        help="verify DOIs against Crossref (O5xx rules; needs network)",
    )
    p.add_argument("--mailto", help="contact e-mail sent to Crossref (polite pool)")
    p.add_argument("--no-cache", action="store_true", help="ignore the on-disk DOI cache")
    p.add_argument(
        "--fix",
        action="store_true",
        help="rewrite .bib files in place to fix F402 (DOI URLs) and F403 (page dashes)",
    )
    p.add_argument("--version", action="version", version=f"bibcheck {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cfg = config.load()
    except ValueError as exc:
        print(f"bibcheck: {exc}", file=sys.stderr)
        return 2

    bib_paths = args.bib or cfg.get("bib") or sorted(glob.glob("*.bib"))
    if not bib_paths:
        print("bibcheck: no .bib files given or found", file=sys.stderr)
        return 2
    tex_paths = args.tex or cfg.get("tex", [])
    select = args.select if args.select is not None else cfg.get("select", [])
    ignore = args.ignore if args.ignore is not None else cfg.get("ignore", [])
    strict = args.strict or bool(cfg.get("strict", False))

    try:
        if args.fix:
            for path in bib_paths:
                new_text, fixes = fixer.fix_text(parser.parse_file(path))
                if fixes:
                    with open(path, "w", encoding="utf-8", newline="") as fh:
                        fh.write(new_text)
                    print(f"fixed {len(fixes)} issue(s) in {path}")
        result = lint_paths(bib_paths, tex_paths, select, ignore)
    except OSError as exc:
        print(f"bibcheck: {exc}", file=sys.stderr)
        return 2

    if args.online:
        lookup = crossref.default_lookup(args.mailto or cfg.get("mailto"), not args.no_cache)
        online = filter_issues(crossref.check(result.bibs, lookup), select, ignore)
        lookup.save()
        result.issues = sort_issues(result.issues + online)

    if args.format == "json":
        json.dump(
            {
                "issues": [i.to_dict() for i in result.issues],
                "summary": {
                    "entries": result.n_entries,
                    "errors": result.errors,
                    "warnings": result.warnings,
                },
            },
            sys.stdout,
            indent=2,
        )
        print()
    else:
        for issue in result.issues:
            print(issue.format())
        print(
            f"{result.errors} error(s), {result.warnings} warning(s) in {result.n_entries} entries"
        )

    failed = result.errors > 0 or (strict and result.warnings > 0)
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
