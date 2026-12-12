param(
    [int[]]$Ports = @(4200, 8000, 8080)
)

$ErrorActionPreference = "Continue"
$Failed = $false

Write-Host ("Cleaning up ports {0}..." -f ($Ports -join ", "))

foreach ($Port in $Ports) {
    # Only terminate actual listeners. Windows can report a listener with an
    # empty State value, so identify it by the zero remote port/address.
    # TIME_WAIT/FIN_WAIT2/CLOSE_WAIT browser sockets must not block startup.
    $Connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
        Where-Object { $_.RemotePort -eq 0 -and $_.RemoteAddress -in @('0.0.0.0', '::', '::0') }
    $ProcessIds = $Connections | Select-Object -ExpandProperty OwningProcess -Unique

    foreach ($ProcessId in $ProcessIds) {
        if (-not $ProcessId) {
            continue
        }

        try {
            Stop-Process -Id $ProcessId -Force -ErrorAction Stop
            Write-Host "Stopped process $ProcessId on port $Port"
        } catch {
            $Failed = $true
            Write-Warning ("Could not stop process {0} on port {1}: {2}" -f $ProcessId, $Port, $_.Exception.Message)
        }
    }
}

if ($Failed) {
    Write-Error "One or more development ports could not be released. Close the older HMS terminal or stop the elevated process before starting a new session."
    exit 1
}
