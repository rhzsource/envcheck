from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_ASSIGNMENT = re.compile(r"^\s*(?:export\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>.*)$")


@dataclass(frozen=True)
class Variable:
    name: str
    line: int
    empty: bool


def parse(text: str) -> dict[str, Variable]:
    variables: dict[str, Variable] = {}
    lines = text.splitlines()
    index = 0

    while index < len(lines):
        line_no = index + 1
        found = _ASSIGNMENT.match(lines[index])
        index += 1
        if found is None:
            continue

        raw = found.group("value").strip()
        quote = raw[:1] if raw[:1] in {'"', "'", "`"} else ""
        if quote:
            body = raw[1:]
            while not _closed(body, quote) and index < len(lines):
                body += "\n" + lines[index]
                index += 1
            value = body.split(quote, 1)[0] if quote in body else body
        elif raw.startswith("#"):
            value = ""
        else:
            value = re.split(r"\s+#", raw, maxsplit=1)[0].strip()

        name = found.group("name")
        variables[name] = Variable(name, line_no, empty=not value.strip())

    return variables


def load(path: Path) -> dict[str, Variable]:
    return parse(path.read_text(encoding="utf-8-sig"))


def _closed(body: str, quote: str) -> bool:
    escaped = False
    for char in body:
        if escaped:
            escaped = False
        elif char == "\\" and quote == '"':
            escaped = True
        elif char == quote:
            return True
    return False
