$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BundlePath = Join-Path (Split-Path $RepoRoot -Parent) "inpatient-docker-bundle.tar"

Push-Location $RepoRoot
try {
    Write-Host "[1/3] Building inpatient-web:latest (linux/amd64)..."
    docker build --platform linux/amd64 -t inpatient-web:latest .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[2/3] Pulling postgres:17-alpine (linux/amd64)..."
    docker pull --platform linux/amd64 postgres:17-alpine
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[3/3] Exporting combined Docker bundle to $BundlePath..."
    docker save -o $BundlePath inpatient-web:latest postgres:17-alpine
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "Done! Offline Docker bundle saved to: $BundlePath"
}
finally {
    Pop-Location
}
