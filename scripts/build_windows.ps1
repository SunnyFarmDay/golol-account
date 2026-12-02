# Build the public Windows onedir package: dist/golol/golol.exe
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "Syncing build dependencies..."
uv sync --group build

Write-Host "Cleaning previous dist/build..."
if (Test-Path dist\golol) { Remove-Item -Recurse -Force dist\golol }
if (Test-Path build\golol) { Remove-Item -Recurse -Force build\golol }

Write-Host "Running PyInstaller..."
uv run --group build pyinstaller --noconfirm golol.spec

$exe = "dist\golol\golol.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not found"
}

Write-Host "OK: $((Resolve-Path $exe).Path)"
Write-Host "Zip dist\golol for GitHub Releases."
