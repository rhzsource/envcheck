# envcheck

[![CI](https://github.com/rhzsource/envcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/rhzsource/envcheck/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Three things describe a project's configuration, and they drift apart constantly: the variables your code reads, the `.env.example` that documents them, and the `.env` on your machine. Someone adds `SENTRY_DSN` to the code and forgets the example. A teammate's app crashes because `STRIPE_KEY` was never set. `DATABSE_URL` sits in `.env` for weeks, doing nothing.

`envcheck` compares all three and tells you exactly what's out of sync.

```text
$ envcheck
Missing from .env (2)
  DATABASE_URL  .env.example:1
  STRIPE_KEY    .env.example:2

Used in code but not in .env.example (1)
  SENTRY_DSN  src/app.py:5, src/worker.js:1

In .env.example but never read in code (1)
  LEGACY_TOKEN  .env.example:3

In .env but not in .env.example (1)
  DATABSE_URL  .env:1  did you mean DATABASE_URL?

Empty in .env (1)
  REDIS_URL  .env:3

3 errors, 3 warnings.
```

It never prints a value, only names and locations, so its output is safe to paste into an issue or keep in CI logs.

No dependencies beyond the Python standard library.

## What it checks

| Finding | Severity | Meaning |
| --- | --- | --- |
| Missing from `.env` | error | Documented in the example, not set locally. Your app will likely fail. |
| Used in code but not in the example | error | The next person to clone the repo won't know it's needed. |
| In the example but never read | warning | Probably dead config, or read by a framework rather than your code. |
| In `.env` but not in the example | warning | Stale or misspelled; a close match is suggested. |
| Empty in `.env` | warning | Declared but blank. |

Errors make `envcheck` exit with `1`. Warnings don't, unless you pass `--strict`.

## Where it looks for variables

| Language | Recognised |
| --- | --- |
| Python | `os.environ["X"]`, `os.environ.get("X")`, `os.getenv("X")`, `environ.setdefault("X")` |
| JavaScript / TypeScript | `process.env.X`, `process.env["X"]`, `import.meta.env.X`, `Deno.env.get("X")`, `Bun.env.X` |
| Go | `os.Getenv("X")`, `os.LookupEnv("X")` |
| Rust | `env::var("X")`, `env::var_os("X")`, `env!("X")`, `option_env!("X")` |
| Ruby | `ENV["X"]`, `ENV.fetch("X")` |
| Docker Compose | `${X}`, `${X:-default}`, `${X?error}` in `docker-compose*.yml` and `compose*.yml` |

Only literal names are detected; `os.getenv(name)` with a variable can't be resolved statically. Dependency and build folders (`node_modules`, `.venv`, `dist`, `target`, …) are skipped.

Variables the OS or common tooling provides, such as `PATH`, `HOME`, `CI`, `NODE_ENV` and Vite's built-in `import.meta.env` keys, are ignored by default.

## Installation

Requires Python 3.11 or newer.

```bash
git clone https://github.com/rhzsource/envcheck.git
cd envcheck
pip install .
```

## Usage

```text
envcheck [PATH] [--example FILE] [--env FILE] [--no-env] [--ignore NAMES] [--strict]
```

| Option | Description |
| --- | --- |
| `PATH` | Project directory. Default: current directory. |
| `--example FILE` | Example file. Default: the first of `.env.example`, `.env.sample`, `.env.template`, `.env.dist`, `example.env`. |
| `--env FILE` | Local env file. Default: `.env`, if it exists. |
| `--no-env` | Ignore the local env file and only compare code with the example. |
| `--ignore NAMES` | Comma-separated names to ignore. Can be repeated. |
| `--strict` | Exit with `1` on warnings too. |

Exit codes: `0` in sync, `1` problems found, `2` invalid usage or no example file.

## In CI

There's no `.env` on a CI runner, which is exactly what `--no-env` is for. It still fails the build when someone reads a new variable without documenting it:

```yaml
- run: pip install git+https://github.com/rhzsource/envcheck.git
- run: envcheck --no-env
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
