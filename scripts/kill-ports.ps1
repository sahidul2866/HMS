param(
    [int[]]$Ports = @(4200, 8000, 8080)
)

$ErrorActionPreference = "Continue"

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
            throw "Could not stop process $ProcessId listening on port $Port. Close the older/elevated HMS server window, then run RUN_WINDOWS.bat again. Details: $($_.Exception.Message)"
        }
    }
}
