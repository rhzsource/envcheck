from __future__ import annotations

import fnmatch
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

_NAME = r"([A-Za-z_][A-Za-z0-9_]*)"
_Q = r"""['"`]"""

PYTHON = (
    re.compile(rf"\benviron(?:\.get|\.setdefault|\.pop)?\s*[\[(]\s*{_Q}{_NAME}{_Q}"),
    re.compile(rf"\bgetenv\s*\(\s*{_Q}{_NAME}{_Q}"),
)
JAVASCRIPT = (
    re.compile(rf"\b(?:process|Bun)\.env\.{_NAME}\b"),
    re.compile(rf"\b(?:process|Bun)\.env\[\s*{_Q}{_NAME}{_Q}\s*\]"),
    re.compile(rf"\bimport\.meta\.env\.{_NAME}\b"),
    re.compile(rf"\bDeno\.env\.get\(\s*{_Q}{_NAME}{_Q}"),
)
GO = (re.compile(rf"\bos\.(?:Getenv|LookupEnv)\(\s*\"{_NAME}\""),)
RUST = (
    re.compile(rf"\benv::var(?:_os)?\(\s*\"{_NAME}\""),
    re.compile(rf"\b(?:option_)?env!\(\s*\"{_NAME}\""),
)
RUBY = (re.compile(rf"\bENV(?:\.fetch\(\s*|\[\s*){_Q}{_NAME}{_Q}"),)
COMPOSE = (re.compile(rf"\$\{{{_NAME}(?:[:?-][^}}]*)?\}}"),)

PATTERNS_BY_SUFFIX = {
    ".py": PYTHON,
    ".js": JAVASCRIPT,
    ".mjs": JAVASCRIPT,
    ".cjs": JAVASCRIPT,
    ".jsx": JAVASCRIPT,
    ".ts": JAVASCRIPT,
    ".mts": JAVASCRIPT,
    ".cts": JAVASCRIPT,
    ".tsx": JAVASCRIPT,
    ".vue": JAVASCRIPT,
    ".svelte": JAVASCRIPT,
    ".astro": JAVASCRIPT,
    ".go": GO,
    ".rs": RUST,
    ".rb": RUBY,
    ".rake": RUBY,
}
COMPOSE_FILES = ("docker-compose*.yml", "docker-compose*.yaml", "compose.yml", "compose.yaml", "compose.*.yml", "compose.*.yaml")

SKIPPED_DIRS = frozenset({
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__", ".tox", ".nox",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build", "target", "vendor",
    ".next", ".nuxt", ".svelte-kit", ".turbo", "coverage", ".idea", ".vscode",
})
MAX_FILE_SIZE = 1_000_000


@dataclass(frozen=True, order=True)
class Location:
    path: str
    line: int

    def __str__(self) -> str:
        return f"{self.path}:{self.line}"


def find_usages(root: Path) -> dict[str, list[Location]]:
    usages: dict[str, set[Location]] = defaultdict(set)
    for path in _source_files(root):
        patterns = _patterns_for(path)
        if not patterns:
            continue
        relative = path.relative_to(root).as_posix()
        for name, line in scan_text(_read(path), patterns):
            usages[name].add(Location(relative, line))
    return {name: sorted(locations) for name, locations in usages.items()}


def scan_text(text: str, patterns: tuple[re.Pattern[str], ...]) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for pattern in patterns:
            found.extend((match.group(1), line_no) for match in pattern.finditer(line))
    return found


def _patterns_for(path: Path) -> tuple[re.Pattern[str], ...]:
    if any(fnmatch.fnmatch(path.name.lower(), pattern) for pattern in COMPOSE_FILES):
        return COMPOSE
    return PATTERNS_BY_SUFFIX.get(path.suffix.lower(), ())


def _source_files(root: Path):
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIPPED_DIRS)
        for filename in sorted(filenames):
            path = Path(directory) / filename
            try:
                if path.is_symlink() or path.stat().st_size > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue
            yield path


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
