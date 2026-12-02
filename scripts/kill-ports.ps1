param(
    [int[]]$Ports = @(4200, 8000, 8080)
)

$ErrorActionPreference = "Stop"

Write-Host ("Cleaning up ports {0}..." -f ($Ports -join ", "))

foreach ($Port in $Ports) {
    $Connections = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    $ProcessIds = $Connections | Select-Object -ExpandProperty OwningProcess -Unique

    foreach ($ProcessId in $ProcessIds) {
        if (-not $ProcessId) {
            continue
        }

        try {
            Stop-Process -Id $ProcessId -Force -ErrorAction Stop
            Write-Host "Stopped process $ProcessId on port $Port"
        } catch {
            Write-Warning "Normal process stop failed for $ProcessId on port $Port. Trying taskkill..."
        }

        # Uvicorn --reload and Angular/npm commonly leave child processes behind.
        # The PID came directly from the target listening port, so terminating its
        # exact process tree is limited to the stale development server.
        & taskkill.exe /PID $ProcessId /T /F | Out-Null
        if ($LASTEXITCODE -ne 0 -and (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
            throw "Could not stop process $ProcessId listening on port $Port. Close the older/elevated HMS server window, then run RUN_WINDOWS.bat again."
        }
    }

    $deadline = (Get-Date).AddSeconds(10)
    do {
        $remainingListeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
        if ($remainingListeners.Count -gt 0) {
            Start-Sleep -Milliseconds 500
        }
    } while ($remainingListeners.Count -gt 0 -and (Get-Date) -lt $deadline)
    if ($remainingListeners.Count -gt 0) {
        throw "Port $Port is still occupied after process cleanup. Close the older/elevated HMS server window, then run RUN_WINDOWS.bat again."
    }
}
