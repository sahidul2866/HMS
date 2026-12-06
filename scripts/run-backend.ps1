$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\backend")
$env:AUTO_DB_BOOTSTRAP = "false"
$env:PYTHONPATH = "."
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
exit $LASTEXITCODE
