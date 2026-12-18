# Run from PowerShell: .\setup.ps1
$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot
try {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        throw "Install uv first: winget install --id=astral-sh.uv -e . Then reopen PowerShell."
    }
    if (-not (Test-Path "pyproject.toml")) {
        throw "Switch to version/full or version/simple before running setup."
    }

    # uv installs the pinned Python and recreates this machine's environment.
    uv sync --locked
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed. Check the error above and retry."
    }

    if (-not (Test-Path ".env")) {
        Copy-Item ".env.example" ".env"
    }

    $app = if (Test-Path "main.py") { "main:app" } else { "app:app" }
    Write-Host "Setup complete. No venv activation is needed."
    Write-Host "Optional: edit .env to set your LLM_API_KEY. Never commit .env."
    Write-Host "Test:  uv run --locked python -m unittest -v"
    Write-Host "Start: uv run --locked python -m uvicorn $app --host 127.0.0.1 --port 8000"
    Write-Host "Docs:  http://127.0.0.1:8000/docs"
}
finally {
    Pop-Location
}
