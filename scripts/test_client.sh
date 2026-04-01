#!/usr/bin/env bash
set -euo pipefail

PYTHON_VERSION="3.12.12"
VENV_NAME="test-python-n8n"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DIST_DIR="$PROJECT_DIR/dist"

# Find the wheel
WHEEL=$(find "$DIST_DIR" -maxdepth 1 -name 'python_n8n-*.whl' -print -quit 2>/dev/null)
if [ -z "$WHEEL" ]; then
    echo "ERROR: No wheel found in $DIST_DIR"
    echo "Run 'python -m build' first."
    exit 1
fi

echo "==> Wheel: $WHEEL"

# Create venv: use pyenv if available, otherwise plain venv
if command -v pyenv &>/dev/null; then
    if [ ! -d "$HOME/.pyenv/versions/$VENV_NAME" ]; then
        echo "==> Creating pyenv virtualenv $VENV_NAME ($PYTHON_VERSION)"
        pyenv virtualenv "$PYTHON_VERSION" "$VENV_NAME"
    else
        echo "==> Virtualenv $VENV_NAME already exists"
    fi
    VENV_PREFIX="$HOME/.pyenv/versions/$VENV_NAME/bin"
else
    VENV_DIR="$PROJECT_DIR/.venvs/$VENV_NAME"
    if [ ! -d "$VENV_DIR" ]; then
        echo "==> Creating venv $VENV_NAME (stdlib venv)"
        python3 -m venv "$VENV_DIR"
    else
        echo "==> Venv $VENV_NAME already exists"
    fi
    VENV_PREFIX="$VENV_DIR/bin"
fi

PIP="$VENV_PREFIX/pip"
PYTHON="$VENV_PREFIX/python"

# Install the wheel + httpx (needed for webhook triggers in tests)
echo "==> Installing wheel into $VENV_NAME"
"$PIP" install --upgrade pip -q
"$PIP" install --force-reinstall "$WHEEL" httpx -q

# Verify import works
echo "==> Verifying import"
"$PYTHON" -c "from n8n import N8nClient, AsyncN8nClient; from n8n._version import __version__; print(f'  python-n8n {__version__} imported successfully')"

# Load .env from project root
if [ -f "$PROJECT_DIR/.env" ]; then
    echo "==> Loading .env"
    set -a
    # shellcheck source=/dev/null
    . "$PROJECT_DIR/.env"
    set +a
fi

# Check required env vars
if [ -z "${N8N_BASE_URL:-}" ] || [ -z "${N8N_API_KEY:-}" ]; then
    echo "ERROR: N8N_BASE_URL and N8N_API_KEY must be set (in .env or environment)"
    exit 1
fi

# Run integration tests
echo "==> Running integration tests against $N8N_BASE_URL"
"$PYTHON" "$SCRIPT_DIR/test_client.py"
EXIT_CODE=$?

# Cleanup
if command -v pyenv &>/dev/null; then
    echo "==> Cleaning up pyenv virtualenv $VENV_NAME"
    pyenv virtualenv-delete -f "$VENV_NAME"
else
    echo "==> Cleaning up venv $VENV_NAME"
    rm -rf "$PROJECT_DIR/.venvs/$VENV_NAME"
fi

exit $EXIT_CODE
