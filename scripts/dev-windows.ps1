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

function Start-PostgresDirect {
    $pgCtl = Join-Path ${env:ProgramFiles} "PostgreSQL\17\bin\pg_ctl.exe"
    $dataDir = Join-Path ${env:ProgramFiles} "PostgreSQL\17\data"
    if (-not (Test-Path -LiteralPath $pgCtl) -or -not (Test-Path -LiteralPath $dataDir)) {
        throw "PostgreSQL 17 direct-start files were not found. Verify PostgreSQL installation and backend/.env DATABASE_URL."
    }
    Write-Host "Starting PostgreSQL directly from its local data directory because the Windows service is not accessible..."
    & $pgCtl start -D $dataDir -w -t 20
    if ($LASTEXITCODE -ne 0) {
        throw "PostgreSQL direct start failed with exit code $LASTEXITCODE."
    }
}

function Start-PostgresAsAdministrator {
    Write-Host "Requesting Administrator permission to inspect/start PostgreSQL..."
    $adminCommand = @"
`$ErrorActionPreference = 'Stop'
`$services = @(Get-Service -Name 'postgresql*' -ErrorAction Stop)
if (`$services.Count -eq 0) { throw 'PostgreSQL Windows service was not found.' }
`$service = `$services | Where-Object Status -eq 'Running' | Select-Object -First 1
if (-not `$service) {
    `$service = `$services | Select-Object -First 1
    Start-Service -Name `$service.Name
    `$service.WaitForStatus('Running', [TimeSpan]::FromSeconds(20))
}
"PostgreSQL service is ready: `$service.Name"
"@
    $elevated = Start-Process -FilePath "powershell.exe" -Verb RunAs -Wait -PassThru -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $adminCommand
    )
    if ($elevated.ExitCode -ne 0) {
        throw "Administrator PostgreSQL command returned exit code $($elevated.ExitCode)."
    }
}

try {
    $postgresServices = @(Get-Service -Name "postgresql*" -ErrorAction Stop)
} catch {
    Start-PostgresAsAdministrator
    $postgresServices = @()
}
if ($postgresServices.Count -eq 0) {
    Write-Host "PostgreSQL service status was checked in the Administrator session. Continuing with the port check."
}

$postgresService = $postgresServices |
    Where-Object Status -eq "Running" |
    Select-Object -First 1
if ($postgresServices.Count -gt 0 -and -not $postgresService) {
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
        Write-Warning "PostgreSQL service '$($postgresService.Name)' could not be opened: $($_.Exception.Message)"
        Start-PostgresDirect
        $postgresService = $null
    }
}

if (-not (Test-NetConnection -ComputerName "127.0.0.1" -Port 5432 -InformationLevel Quiet)) {
    try {
        Start-PostgresDirect
    } catch {
        $serviceLabel = if ($postgresService) { " service '$($postgresService.Name)'" } else { "" }
        throw "PostgreSQL$serviceLabel is not accepting connections on 127.0.0.1:5432. Verify backend/.env DATABASE_URL. Details: $($_.Exception.Message)"
    }
}
if (-not (Test-NetConnection -ComputerName "127.0.0.1" -Port 5432 -InformationLevel Quiet)) {
    throw "PostgreSQL is still not accepting connections on 127.0.0.1:5432 after direct start."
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
    & npx concurrently -n backend,frontend -c blue,green $BackendCommand $FrontendCommand
} else {
    & npx concurrently -n viewer,backend,frontend -c magenta,blue,green $ViewerCommand $BackendCommand $FrontendCommand
}
