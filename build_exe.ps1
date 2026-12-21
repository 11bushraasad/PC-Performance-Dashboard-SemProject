# Build standalone Windows executable for PC Performance Dashboard (MONITOR.exe)
# Usage: .\build_exe.ps1

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $RepoRoot

try {
    $Python = ".\backend\.venv\Scripts\python.exe"
    $BackendSrc = Join-Path $RepoRoot "backend\src"
    $FrontendRoot = Join-Path $RepoRoot "frontend\desktop"
    $ReadOnlyCache = ".\build\MONITOR\localpycs"
    $FontAssets = Join-Path $FrontendRoot "assets"

    if (-not (Test-Path $Python)) {
        throw "Virtual environment not found at $Python"
    }

    if (Test-Path $ReadOnlyCache) {
        & attrib.exe -R $ReadOnlyCache /S /D
        if ($LASTEXITCODE -ne 0) {
            throw "Could not clear the read-only flag on the PyInstaller build cache."
        }
    }

    Write-Host "Building MONITOR.exe with PyInstaller..." -ForegroundColor Cyan

    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --name "MONITOR" `
        --specpath ".\build\spec" `
        --paths $BackendSrc `
        --paths $FrontendRoot `
        --add-data "$FontAssets;assets" `
        desktop_app.py

    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed with exit code $LASTEXITCODE"
    }

    Write-Host "`nBuild complete! Executable location:" -ForegroundColor Green
    Write-Host "  $(Resolve-Path 'dist\MONITOR.exe')" -ForegroundColor Yellow
}
finally {
    Pop-Location
}
