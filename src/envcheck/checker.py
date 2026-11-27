from __future__ import annotations

import difflib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from envcheck.dotenv import Variable
from envcheck.usage import Location

DEFAULT_IGNORE = frozenset({
    "PATH", "HOME", "USER", "USERNAME", "USERPROFILE", "PWD", "SHELL", "TERM", "LANG",
    "TMP", "TEMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOSTNAME", "CI", "NODE_ENV",
    "DEV", "PROD", "MODE", "SSR", "BASE_URL",
})


@dataclass(frozen=True)
class Extra:
    variable: Variable
    suggestion: str | None


@dataclass
class Report:
    missing: list[Variable] = field(default_factory=list)
    undocumented: dict[str, list[Location]] = field(default_factory=dict)
    unused: list[Variable] = field(default_factory=list)
    extra: list[Extra] = field(default_factory=list)
    empty: list[Variable] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return len(self.missing) + len(self.undocumented)

    @property
    def warnings(self) -> int:
        return len(self.unused) + len(self.extra) + len(self.empty)


def check(
    example: Mapping[str, Variable],
    env: Mapping[str, Variable] | None,
    usages: Mapping[str, list[Location]],
    ignore: Iterable[str] = (),
) -> Report:
    ignored = DEFAULT_IGNORE | set(ignore)
    report = Report()

    report.undocumented = {
        name: locations
        for name, locations in sorted(usages.items())
        if name not in example and name not in ignored
    }
    report.unused = [
        variable
        for name, variable in sorted(example.items())
        if name not in usages and name not in ignored
    ]

    if env is not None:
        report.missing = [v for name, v in sorted(example.items()) if name not in env]
        report.extra = [
            Extra(v, _closest(name, example))
            for name, v in sorted(env.items())
            if name not in example and name not in ignored
        ]
        report.empty = [v for name, v in sorted(env.items()) if v.empty and name in example]

    return report


def _closest(name: str, candidates: Iterable[str]) -> str | None:
    matches = difflib.get_close_matches(name, list(candidates), n=1, cutoff=0.75)
    return matches[0] if matches else None
