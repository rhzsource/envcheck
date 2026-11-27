from pathlib import Path

import pytest

from envcheck.cli import EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE, main

Capture = pytest.CaptureFixture[str]


def project(root: Path, files: dict[str, str]) -> Path:
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


@pytest.fixture
def messy(tmp_path: Path) -> Path:
    return project(tmp_path, {
        ".env.example": "DATABASE_URL=\nSECRET_KEY=\nLEGACY_TOKEN=\n",
        ".env": "DATABSE_URL=postgres://user:hunter2@db/app\nSECRET_KEY=\n",
        "app.py": 'import os\nos.environ["DATABASE_URL"]\nos.getenv("SECRET_KEY")\nos.getenv("SENTRY_DSN")\n',
    })


def test_full_report(messy: Path, capsys: Capture) -> None:
    assert main([str(messy)]) == EXIT_PROBLEMS

    out = capsys.readouterr().out
    assert "Missing from .env (2)" in out
    assert "DATABASE_URL  .env.example:1" in out
    assert "Used in code but not in .env.example (1)" in out
    assert "SENTRY_DSN  app.py:4" in out
    assert "In .env.example but never read in code (1)" in out
    assert "did you mean DATABASE_URL?" in out
    assert "Empty in .env (1)" in out
    assert "3 errors, 3 warnings." in out


def test_values_are_never_printed(messy: Path, capsys: Capture) -> None:
    main([str(messy)])
    assert "hunter2" not in capsys.readouterr().out


def test_no_env_mode_for_ci(messy: Path, capsys: Capture) -> None:
    assert main([str(messy), "--no-env"]) == EXIT_PROBLEMS

    out = capsys.readouterr().out
    assert "Missing from" not in out
    assert "1 error, 1 warning." in out


def test_ignore_and_clean_project(messy: Path, capsys: Capture) -> None:
    code = main([str(messy), "--no-env", "--ignore", "SENTRY_DSN", "--ignore", "LEGACY_TOKEN,OTHER"])

    assert code == EXIT_OK
    assert "All good: 3 variables in sync." in capsys.readouterr().out


def test_warnings_pass_unless_strict(tmp_path: Path, capsys: Capture) -> None:
    project(tmp_path, {".env.example": "USED=\nUNUSED=\n", "a.py": 'os.getenv("USED")'})

    assert main([str(tmp_path), "--no-env"]) == EXIT_OK
    assert main([str(tmp_path), "--no-env", "--strict"]) == EXIT_PROBLEMS


def test_alternative_example_name_and_explicit_files(tmp_path: Path, capsys: Capture) -> None:
    project(tmp_path, {
        ".env.sample": "A=\n",
        "config/local.env": "A=1\n",
        "a.py": 'os.getenv("A")',
    })

    assert main([str(tmp_path), "--env", str(tmp_path / "config/local.env")]) == EXIT_OK
    assert "All good: 1 variable in sync." in capsys.readouterr().out


def test_missing_example(tmp_path: Path, capsys: Capture) -> None:
    assert main([str(tmp_path)]) == EXIT_USAGE
    assert "no example file found" in capsys.readouterr().err


def test_missing_explicit_env(tmp_path: Path, capsys: Capture) -> None:
    project(tmp_path, {".env.example": "A=\n"})
    assert main([str(tmp_path), "--env", str(tmp_path / "nope.env")]) == EXIT_USAGE


def test_not_a_directory(tmp_path: Path, capsys: Capture) -> None:
    assert main([str(tmp_path / "missing")]) == EXIT_USAGE
