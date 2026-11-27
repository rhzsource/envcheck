from envcheck.checker import check
from envcheck.dotenv import parse
from envcheck.usage import Location

EXAMPLE = parse("DATABASE_URL=\nSECRET_KEY=\nLEGACY_TOKEN=\nREDIS_URL=\n")
USAGES = {
    "DATABASE_URL": [Location("app.py", 1)],
    "SECRET_KEY": [Location("app.py", 2)],
    "REDIS_URL": [Location("worker.py", 1)],
    "SENTRY_DSN": [Location("app.py", 9)],
    "HOME": [Location("app.py", 10)],
}


def test_code_versus_example_without_env() -> None:
    report = check(EXAMPLE, None, USAGES)

    assert list(report.undocumented) == ["SENTRY_DSN"]
    assert [v.name for v in report.unused] == ["LEGACY_TOKEN"]
    assert report.missing == []
    assert report.extra == []
    assert report.errors == 1
    assert report.warnings == 1


def test_env_comparison() -> None:
    env = parse("DATABSE_URL=postgres://x\nSECRET_KEY=abc\nLEGACY_TOKEN=t\nREDIS_URL=\nPAGER=less\n")

    report = check(EXAMPLE, env, USAGES)

    assert [v.name for v in report.missing] == ["DATABASE_URL"]
    assert [(e.variable.name, e.suggestion) for e in report.extra] == [
        ("DATABSE_URL", "DATABASE_URL"),
        ("PAGER", None),
    ]
    assert [v.name for v in report.empty] == ["REDIS_URL"]


def test_ignore_list_applies_everywhere() -> None:
    env = parse("DATABASE_URL=1\nSECRET_KEY=1\nLEGACY_TOKEN=1\nREDIS_URL=1\nPAGER=less\n")

    report = check(EXAMPLE, env, USAGES, ignore={"SENTRY_DSN", "LEGACY_TOKEN", "PAGER"})

    assert report.errors == 0
    assert report.warnings == 0


def test_default_ignore_covers_os_variables() -> None:
    report = check(EXAMPLE, None, {"HOME": [Location("a.py", 1)], "PATH": [Location("a.py", 2)]})
    assert report.undocumented == {}
