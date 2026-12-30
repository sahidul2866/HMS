$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\frontend")

# Angular 22 needs a newer Node than some existing Windows installations.
# Keep the fallback local to HMS and leave the system installation alone.
$nodeVersion = [version](& node.exe -p "process.versions.node")
$supported = ($nodeVersion.Major -eq 22 -and $nodeVersion -ge [version]"22.22.3") -or
             ($nodeVersion.Major -eq 24 -and $nodeVersion -ge [version]"24.15.0") -or
             ($nodeVersion.Major -ge 26)
if (-not $supported) {
    $arch = & node.exe -p "process.arch"
    $runtime = Join-Path $PSScriptRoot "..\.runtime\saveon-node24"
    $bin = Join-Path $runtime "node_modules\node-win-$arch\bin"
    if (-not (Test-Path -LiteralPath (Join-Path $bin "node.exe"))) {
        Write-Host "Installing project-local Node 24 for Angular..."
        & npm.cmd install --prefix $runtime --no-save --no-audit --no-fund --ignore-scripts "node-win-${arch}@24.24.0"
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    $env:Path = "$bin;$env:Path"
}

# node_modules survives branch switches, including the upgrade from Angular 19.
$manifest = Get-Content -LiteralPath "package.json" -Raw | ConvertFrom-Json
$required = @{
    "@angular/core" = $manifest.dependencies.'@angular/core'
    "@angular/cli"  = $manifest.devDependencies.'@angular/cli'
}
foreach ($package in $required.Keys) {
    $file = "node_modules/$package/package.json"
    if (-not (Test-Path -LiteralPath $file) -or
        (Get-Content -LiteralPath $file -Raw | ConvertFrom-Json).version -ne $required[$package]) {
        Write-Host "Installing frontend dependencies for this branch..."
        & npm.cmd install --no-save --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        break
    }
}

& npm.cmd start -- --port 4200
exit $LASTEXITCODE
