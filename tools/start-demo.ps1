# Windows PowerShell 5.1+ / PowerShell 7. Run from any directory after installing and building.
[CmdletBinding()]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root 'backend'
$web = Join-Path $root 'web'
$apiExe = Join-Path $backend '.venv\Scripts\cuunan-api.exe'
$webUrl = 'http://127.0.0.1:3000'
$apiUrl = 'http://127.0.0.1:8000'
$logs = Join-Path $env:TEMP 'kairos-offline'
$run = Get-Date -Format 'yyyyMMdd-HHmmss'

function Wait-KairosEndpoint([string]$Url) {
    $until = (Get-Date).AddSeconds(45)
    do {
        try { return Invoke-RestMethod -Uri $Url -TimeoutSec 3 -UseBasicParsing }
        catch { Start-Sleep -Milliseconds 500 }
    } while ((Get-Date) -lt $until)
    throw "Cannot reach $Url. See $logs"
}

if (!$CheckOnly) {
    foreach ($file in @($apiExe, 'web\.next\BUILD_ID', 'web\node_modules\next\dist\bin\next',
                         'web\public\tiles\vn-dak-lak.pmtiles', 'web\public\basemaps-assets\fonts\Noto Sans Regular\0-255.pbf')) {
        $path = if ([IO.Path]::IsPathRooted($file)) { $file } else { Join-Path $root $file }
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing $path. See docs/HUIT-SSIIC-2026/11-runbook-chung-ket.md" }
    }
    $node = (Get-Command node.exe -CommandType Application | Select-Object -First 1).Source
    if (Get-NetTCPConnection -LocalPort 3000,8000 -State Listen -ErrorAction SilentlyContinue) {
        throw 'Port 3000 or 8000 is in use. Nothing was stopped. To verify existing services, use -CheckOnly.'
    }
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $env:CUUNAN_API_HOST = '127.0.0.1'
    $env:CUUNAN_API_PORT = '8000'
    $env:CUUNAN_MODE = 'OFFLINE'
    $env:CUUNAN_LLM_PROVIDER = 'none'
    $env:CUUNAN_STORE_BACKEND = 'sqlite'
    $env:CUUNAN_CHECKPOINT_BACKEND = 'sqlite'
    $env:CUUNAN_PERSIST_LEDGER = 'true'
    $env:PYTHONIOENCODING = 'utf-8'
    $env:NEXT_TELEMETRY_DISABLED = '1'
    $api = Start-Process -FilePath $apiExe -WorkingDirectory $backend -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput "$logs\$run-api.log" -RedirectStandardError "$logs\$run-api.err"
    Write-Output "API launcher $($api.Id). Logs in $logs"
}
$health = Wait-KairosEndpoint "$apiUrl/health"
if ($health.status -ne 'ok' -or $health.mode -ne 'OFFLINE' -or $health.llm_provider -ne 'none' -or
    !$health.ledger_valid -or !$health.store_durable) { throw "Check the API mode, ledger and SQLite store. See $logs" }

if (!$CheckOnly) {
    $next = Start-Process -FilePath $node -WorkingDirectory $web -WindowStyle Hidden -PassThru `
        -ArgumentList 'node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','3000' `
        -RedirectStandardOutput "$logs\$run-web.log" -RedirectStandardError "$logs\$run-web.err"
    Write-Output "Web PID $($next.Id)"
}
$map = Wait-KairosEndpoint "$webUrl/basemap-status"
if (!$map.tiles -or !$map.labels) { throw 'Missing local map or labels.' }
$code = curl.exe --silent --show-error --noproxy '*' --max-time 10 --range 0-7 --output NUL --write-out '%{http_code}' "$webUrl/tiles/vn-dak-lak.pmtiles"
if ($code -ne '206') { throw "Map range request returned $code instead of 206." }
Write-Output "OFFLINE | SQLite | ledger OK | tiles + labels OK | HTTP 206"
Write-Output "Desk $webUrl/   Citizen $webUrl/gui-yeu-cau"
Get-NetTCPConnection -State Listen -LocalPort 8000,3000 | Select-Object LocalAddress,LocalPort,OwningProcess
