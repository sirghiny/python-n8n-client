# Contributing to python-n8n

Thanks for your interest in contributing! This guide covers everything you need to get started.

## Prerequisites

- Python 3.10+
- [pyenv](https://github.com/pyenv/pyenv) (recommended)
- Docker (for e2e tests only)

## Development Setup

```bash
# Clone the repo
git clone https://github.com/sirghiny/python-n8n.git
cd python-n8n

# Set up with pyenv (recommended)
make pyenv

# Or manually
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

## Running the Toolchain

```bash
make lint          # ruff check
make format        # ruff format
make typecheck     # mypy --strict
make test          # unit tests (no Docker needed)
make e2e           # e2e tests (requires Docker n8n)
make check         # lint + typecheck + all tests
```

All code must pass `make check` before merging.

## Code Style

- **Formatter/linter:** ruff (line length: 100)
- **Type checker:** mypy with `--strict`
- **Imports:** `from __future__ import annotations` in every file
- **Union syntax:** `X | Y`, not `Union[X, Y]`
- **Docstrings:** Google-style, required on all public functions

## Architecture

The dependency graph is strictly one-directional:

```
client -> resources -> _http / _pagination -> models / exceptions
```

- Never import from `resources` inside `models`.
- Never import `_http` or `client` from `builder.py`.
- Models live in `src/n8n/models/` and contain no I/O or side effects.
- Resources live in `src/n8n/resources/` and are thin wrappers over `_http`.

## Submitting a Pull Request

1. Fork the repo and create a branch from `main`.
2. Make your changes, keeping one concern per PR.
3. Add or update tests for any new/changed functionality.
4. Update `CHANGELOG.md` under `[Unreleased]` if the change is user-facing.
5. Run `make check` to verify everything passes.
6. Open a PR with a clear description of what and why.

## Reporting Bugs

Open an issue using the bug report template. Please include:

- Python version
- python-n8n version (`python -c "import n8n; print(n8n.__version__)"`)
- n8n server version (if relevant)
- Minimal reproduction steps
- Full traceback

## Code of Conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.
