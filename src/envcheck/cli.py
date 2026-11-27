from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from envcheck import __version__
from envcheck.checker import Report, check
from envcheck.dotenv import Variable, load
from envcheck.usage import Location, find_usages

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_USAGE = 2

EXAMPLE_NAMES = (".env.example", ".env.sample", ".env.template", ".env.dist", "example.env")
MAX_LOCATIONS = 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Keep .env, .env.example and the variables your code actually reads in sync.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("path", type=Path, nargs="?", default=Path("."), help="project directory (default: current)")
    parser.add_argument("--example", type=Path, metavar="FILE", help=f"example file (default: first of {', '.join(EXAMPLE_NAMES)})")
    parser.add_argument("--env", type=Path, metavar="FILE", help="local env file (default: .env)")
    parser.add_argument("--no-env", action="store_true", help="skip the local env file, e.g. in CI")
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="NAMES",
        help="comma-separated variable names to ignore; repeatable",
    )
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.path.resolve()

    if not root.is_dir():
        print(f"envcheck: not a directory: {args.path}", file=sys.stderr)
        return EXIT_USAGE

    example_path = _resolve_example(root, args.example)
    if example_path is None:
        print(
            f"envcheck: no example file found in {args.path} (looked for {', '.join(EXAMPLE_NAMES)}); use --example",
            file=sys.stderr,
        )
        return EXIT_USAGE

    env_path = None if args.no_env else (args.env or root / ".env")
    try:
        example = load(example_path)
        env = load(env_path) if env_path is not None and (args.env or env_path.is_file()) else None
    except OSError as exc:
        print(f"envcheck: {exc}", file=sys.stderr)
        return EXIT_USAGE

    ignore = {name.strip() for group in args.ignore for name in group.split(",") if name.strip()}
    report = check(example, env, find_usages(root), ignore)

    _print_report(report, _label(root, example_path), _label(root, env_path) if env is not None else None)
    return _exit_code(report, args.strict, len(example))


def _resolve_example(root: Path, explicit: Path | None) -> Path | None:
    if explicit is not None:
        return explicit
    return next((root / name for name in EXAMPLE_NAMES if (root / name).is_file()), None)


def _print_report(report: Report, example: str, env: str | None) -> None:
    sections: list[tuple[str, list[tuple[str, str]]]] = [
        (f"Missing from {env}", [(v.name, f"{example}:{v.line}") for v in report.missing]),
        (
            f"Used in code but not in {example}",
            [(name, _locations(locations)) for name, locations in report.undocumented.items()],
        ),
        (f"In {example} but never read in code", [(v.name, f"{example}:{v.line}") for v in report.unused]),
        (
            f"In {env} but not in {example}",
            [(e.variable.name, _extra_note(env, e.variable, e.suggestion)) for e in report.extra],
        ),
        (f"Empty in {env}", [(v.name, f"{env}:{v.line}") for v in report.empty]),
    ]

    printed = False
    for title, rows in sections:
        if not rows:
            continue
        if printed:
            print()
        width = max(len(name) for name, _ in rows)
        print(f"{title} ({len(rows)})")
        for name, detail in rows:
            print(f"  {name:<{width}}  {detail}")
        printed = True

    if printed:
        print(f"\n{_count(report.errors, 'error')}, {_count(report.warnings, 'warning')}.")


def _exit_code(report: Report, strict: bool, declared: int) -> int:
    if report.errors or (strict and report.warnings):
        return EXIT_PROBLEMS
    if not report.warnings:
        print(f"All good: {_count(declared, 'variable')} in sync.")
    return EXIT_OK


def _locations(locations: list[Location]) -> str:
    shown = ", ".join(str(location) for location in locations[:MAX_LOCATIONS])
    hidden = len(locations) - MAX_LOCATIONS
    return f"{shown} (+{hidden} more)" if hidden > 0 else shown


def _extra_note(env: str | None, variable: Variable, suggestion: str | None) -> str:
    note = f"{env}:{variable.line}"
    return f"{note}  did you mean {suggestion}?" if suggestion else note


def _label(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _count(amount: int, noun: str) -> str:
    return f"{amount} {noun}" if amount == 1 else f"{amount} {noun}s"
