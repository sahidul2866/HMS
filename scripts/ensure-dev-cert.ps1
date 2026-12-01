param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "..\.runtime\dev-cert"),
    [switch]$Trust
)

$ErrorActionPreference = "Stop"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$python = Join-Path $repoRoot "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

& $python (Join-Path $PSScriptRoot "dev-cert.py") $OutputDirectory
if ($LASTEXITCODE -ne 0) {
    throw "Unable to generate the local HTTPS certificate. Install the backend Python dependencies and retry."
}

$certificate = Join-Path $OutputDirectory "cert.cer"
if ($Trust) {
    $existing = Get-ChildItem Cert:\CurrentUser\Root | Where-Object { $_.Subject -eq "CN=MediProfit local development" }
    if (-not $existing) {
        Import-Certificate -FilePath $certificate -CertStoreLocation Cert:\CurrentUser\Root -Confirm:$false | Out-Null
        Write-Host "Trusted local HTTPS certificate installed for the current Windows user."
    }
} else {
    Write-Host "Local HTTPS certificate is ready: $certificate"
    Write-Host "Run this once to trust it in Windows: powershell -ExecutionPolicy Bypass -File scripts\ensure-dev-cert.ps1 -Trust"
}
