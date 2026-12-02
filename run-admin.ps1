# Launch Account Launcher elevated (UAC prompt).
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pythonw)) {
    Write-Error "Missing $pythonw — run: uv sync"
    exit 1
}
Start-Process -FilePath $pythonw -ArgumentList "-m","riot_login" -WorkingDirectory $root -Verb RunAs
