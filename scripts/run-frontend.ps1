$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\frontend")
& npm start -- --port 4200
exit $LASTEXITCODE
