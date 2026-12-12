param(
    [switch]$SkipPacs,
    [switch]$NoViewer
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$BootstrapScript = Join-Path $RepoRoot "backend\scripts\dev-bootstrap.ps1"
$KillPortsScript = Join-Path $RepoRoot "scripts\kill-ports.ps1"
$BackendCommand = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$RepoRoot\scripts\run-backend.ps1`""
$FrontendCommand = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$RepoRoot\scripts\run-frontend.ps1`""
$ViewerCommand = ".\scripts\run-viewer.cmd"

Set-Location $RepoRoot

& powershell -NoProfile -ExecutionPolicy Bypass -File $KillPortsScript
if ($LASTEXITCODE -ne 0) {
    throw "HMS startup stopped before launching services because an existing process still owns a required development port."
}
& powershell -NoProfile -ExecutionPolicy Bypass -File $BootstrapScript

if (-not $SkipPacs) {
    $Docker = Get-Command docker -ErrorAction SilentlyContinue
    if ($Docker) {
        Write-Host "Starting PACS server..."
        & docker compose -f docker-compose.pacs.yml down --remove-orphans
        & docker compose -f docker-compose.pacs.yml up -d
        if ($LASTEXITCODE -eq 0) {
            Start-Sleep -Seconds 5
            Write-Host "PACS services started: Orthanc http://localhost:8042"
        } else {
            Write-Warning "PACS docker start failed; continuing HMS dev server."
        }
    } else {
        Write-Warning "Docker was not found; skipping PACS services."
    }
}

if ($NoViewer) {
    & npx concurrently --kill-others-on-fail -n backend,frontend -c blue,green $BackendCommand $FrontendCommand
} else {
    & npx concurrently --kill-others-on-fail -n viewer,backend,frontend -c magenta,blue,green $ViewerCommand $BackendCommand $FrontendCommand
}
