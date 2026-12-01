param(
    [switch]$SkipPacs,
    [switch]$NoViewer
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$BootstrapScript = Join-Path $RepoRoot "backend\scripts\dev-bootstrap.ps1"
$KillPortsScript = Join-Path $RepoRoot "scripts\kill-ports.ps1"
$BackendCommand = ".\scripts\run-backend.cmd"
$FrontendCommand = ".\scripts\run-frontend.cmd"
$ViewerCommand = ".\scripts\run-viewer.cmd"

Set-Location $RepoRoot

$postgresServices = @(Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue)
if ($postgresServices.Count -eq 0) {
    throw "PostgreSQL Windows service was not found. Install PostgreSQL 17 and ensure the database service is available."
}

$postgresService = $postgresServices |
    Where-Object Status -eq "Running" |
    Select-Object -First 1
if (-not $postgresService) {
    $postgresService = $postgresServices | Select-Object -First 1
    Write-Host "PostgreSQL is stopped. Starting service $($postgresService.Name)..."
    try {
        try {
            Start-Service -Name $postgresService.Name -ErrorAction Stop
        } catch {
            Write-Host "Requesting Administrator permission to start PostgreSQL..."
            $serviceName = $postgresService.Name.Replace("'", "''")
            $adminCommand = "Set-Service -Name '$serviceName' -StartupType Manual; Start-Service -Name '$serviceName'"
            $elevated = Start-Process -FilePath "powershell.exe" -Verb RunAs -Wait -PassThru -ArgumentList @(
                "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $adminCommand
            )
            if ($elevated.ExitCode -ne 0) {
                throw "Administrator start command returned exit code $($elevated.ExitCode)."
            }
        }
        $postgresService.Refresh()
        $postgresService.WaitForStatus("Running", [TimeSpan]::FromSeconds(15))
    } catch {
        throw "PostgreSQL service '$($postgresService.Name)' is stopped and could not be started. Run this launcher once as Administrator, then retry. Details: $($_.Exception.Message)"
    }
}

if (-not (Test-NetConnection -ComputerName "127.0.0.1" -Port 5432 -InformationLevel Quiet)) {
    throw "PostgreSQL service '$($postgresService.Name)' is running, but 127.0.0.1:5432 is not accepting connections. Check backend/.env DATABASE_URL and PostgreSQL configuration."
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $BootstrapScript
if ($LASTEXITCODE -ne 0) {
    throw "Backend database bootstrap failed with exit code $LASTEXITCODE."
}

& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot "scripts\ensure-dev-cert.ps1")
if ($LASTEXITCODE -ne 0) {
    throw "Local HTTPS certificate setup failed."
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $KillPortsScript
if ($LASTEXITCODE -ne 0) {
    throw "HMS could not free the development ports. Close the older server window and run RUN_WINDOWS.bat again."
}

$deadline = (Get-Date).AddSeconds(15)
$remainingListeners = @()
do {
    $remainingListeners = @(Get-NetTCPConnection -State Listen -LocalPort 4200, 8000 -ErrorAction SilentlyContinue |
        Where-Object { $_.OwningProcess -gt 0 })
    if ($remainingListeners.Count -gt 0) {
        Start-Sleep -Milliseconds 500
    }
} while ($remainingListeners.Count -gt 0 -and (Get-Date) -lt $deadline)
if ($remainingListeners.Count -gt 0) {
    $details = $remainingListeners |
        Sort-Object LocalPort, OwningProcess -Unique |
        ForEach-Object { "port $($_.LocalPort) (PID $($_.OwningProcess))" }
    throw "HMS cannot start because these ports are still in use after cleanup: $($details -join ', '). Close the elevated/old server console, then run RUN_WINDOWS.bat again."
}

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
    & npx concurrently -k -n backend,frontend -c blue,green $BackendCommand $FrontendCommand
} else {
    & npx concurrently -k -n viewer,backend,frontend -c magenta,blue,green $ViewerCommand $BackendCommand $FrontendCommand
}
