param(
    [switch]$SkipBackend,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendPython = Join-Path $projectRoot "backend/.venv/Scripts/python.exe"

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)] [string]$Label,
        [Parameter(Mandatory = $true)] [scriptblock]$Command
    )

    Write-Host "`n==> $Label" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "$Label failed with exit code $LASTEXITCODE."
    }
}

Set-Location $projectRoot

if (-not $SkipBackend) {
    if (-not (Test-Path -LiteralPath $backendPython)) {
        throw "Missing backend/.venv. Run: python -m venv backend/.venv; backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt"
    }

    Invoke-Checked "Backend dependency/import check" {
        & $backendPython -c "from pydantic import model_validator; from pydantic_settings import BaseSettings, SettingsConfigDict; import pytest; print('Backend imports OK')"
    }

    $env:PYTHONPATH = "$projectRoot;$projectRoot/backend"
    Invoke-Checked "Authoritative guarded backend suite" {
        & $backendPython -m pytest backend/app/tests -m "not live_github and not docker_runner" -q
    }
    Invoke-Checked "Legacy repository contract checks" {
        & $backendPython -m pytest tests/unit/test_repository_repository.py -c backend/pytest.ini --confcutdir=tests -q
    }
}

if (-not $SkipFrontend) {
    $frontendRoot = Join-Path $projectRoot "frontend"
    if (-not (Test-Path -LiteralPath (Join-Path $frontendRoot "node_modules"))) {
        throw "Missing frontend/node_modules. Run 'npm.cmd ci' from frontend first."
    }

    Push-Location $frontendRoot
    try {
        Invoke-Checked "Frontend tests" { & npm.cmd test }
        Invoke-Checked "Frontend production build" { & npm.cmd run build }
        Invoke-Checked "Frontend ESLint" { & npm.cmd run lint }
    }
    finally {
        Pop-Location
    }
}

Write-Host "`nAll requested DevPilot verification checks passed." -ForegroundColor Green
