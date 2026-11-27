from pathlib import Path

import pytest

from envcheck.usage import COMPOSE, GO, JAVASCRIPT, PYTHON, RUBY, RUST, find_usages, scan_text


@pytest.mark.parametrize(
    ("patterns", "code", "names"),
    [
        (PYTHON, 'os.environ["A"]', ["A"]),
        (PYTHON, "os.environ.get('B', 'x')", ["B"]),
        (PYTHON, 'environ.setdefault("C", "1")', ["C"]),
        (PYTHON, 'os.getenv("D")', ["D"]),
        (PYTHON, "settings[\"NOT_ENV\"]", []),
        (JAVASCRIPT, "const a = process.env.API_URL;", ["API_URL"]),
        (JAVASCRIPT, "process.env['SECRET']", ["SECRET"]),
        (JAVASCRIPT, "import.meta.env.VITE_KEY", ["VITE_KEY"]),
        (JAVASCRIPT, 'Deno.env.get("TOKEN")', ["TOKEN"]),
        (JAVASCRIPT, "Bun.env.PORT", ["PORT"]),
        (JAVASCRIPT, "process.env", []),
        (GO, 'os.Getenv("DB_HOST")', ["DB_HOST"]),
        (GO, 'v, ok := os.LookupEnv("DEBUG")', ["DEBUG"]),
        (RUST, 'std::env::var("RUST_KEY")', ["RUST_KEY"]),
        (RUST, 'env!("BUILD_ID")', ["BUILD_ID"]),
        (RUST, 'option_env!("OPT")', ["OPT"]),
        (RUBY, 'ENV["RAILS_KEY"]', ["RAILS_KEY"]),
        (RUBY, "ENV.fetch('REDIS_URL')", ["REDIS_URL"]),
        (COMPOSE, "image: app:${TAG:-latest}", ["TAG"]),
        (COMPOSE, "password: ${DB_PASSWORD?required}", ["DB_PASSWORD"]),
        (COMPOSE, "a: ${A} b: ${B}", ["A", "B"]),
    ],
)
def test_patterns(patterns, code: str, names: list[str]) -> None:
    assert [name for name, _ in scan_text(code, patterns)] == names


def test_find_usages_walks_project_and_skips_vendored(tmp_path: Path) -> None:
    files = {
        "app/main.py": 'import os\n\nkey = os.getenv("API_KEY")\n',
        "web/src/index.ts": "fetch(process.env.API_URL)\nconsole.log(process.env.API_KEY)\n",
        "docker-compose.yml": "services:\n  db:\n    image: postgres:${PG_VERSION:-16}\n",
        "node_modules/lib/index.js": "process.env.FROM_DEPENDENCY",
        ".venv/lib/site.py": 'os.getenv("FROM_VENV")',
        "README.md": "process.env.IN_DOCS",
    }
    for relative, content in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    usages = find_usages(tmp_path)

    assert set(usages) == {"API_KEY", "API_URL", "PG_VERSION"}
    assert [str(loc) for loc in usages["API_KEY"]] == ["app/main.py:3", "web/src/index.ts:2"]
    assert [str(loc) for loc in usages["PG_VERSION"]] == ["docker-compose.yml:3"]
