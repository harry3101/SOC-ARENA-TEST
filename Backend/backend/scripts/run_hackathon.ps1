# SOC Arena backend — sized for ~500 concurrent arena participants.
# Keep a SINGLE uvicorn worker: SSE + in-memory sim/ops state are process-local.
# Prefer more file descriptors / backlog over multiple workers.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
  Write-Host "Creating venv + installing requirements..."
  py -3 -m venv .venv
  & (Join-Path $Root ".venv\Scripts\pip.exe") install -r requirements.txt
}

$env:PYTHONUNBUFFERED = "1"
# Optional: raise Windows socket backlog friendliness via uvicorn flags below.

Write-Host "Starting SOC Arena API for hackathon load (1 worker, high concurrency)..."
& (Join-Path $Root ".venv\Scripts\uvicorn.exe") app.main:app `
  --host 0.0.0.0 `
  --port 8000 `
  --workers 1 `
  --loop asyncio `
  --http h11 `
  --limit-concurrency 2000 `
  --backlog 2048 `
  --timeout-keep-alive 75 `
  --timeout-graceful-shutdown 15
