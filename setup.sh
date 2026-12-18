#!/bin/sh
# Run from Terminal: sh setup.sh
set -eu
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
    echo "Install uv first: https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi
if [ ! -f pyproject.toml ]; then
    echo "Switch to version/full or version/simple before running setup." >&2
    exit 1
fi

# uv installs the pinned Python and recreates this machine's environment.
uv sync --locked

if [ ! -f .env ]; then
    cp .env.example .env
fi

if [ -f main.py ]; then app=main:app; else app=app:app; fi
echo "Setup complete. No venv activation is needed."
echo "Optional: edit .env to set your LLM_API_KEY. Never commit .env."
echo "Test:  uv run --locked python -m unittest -v"
echo "Start: uv run --locked python -m uvicorn $app --host 127.0.0.1 --port 8000"
echo "Docs:  http://127.0.0.1:8000/docs"
