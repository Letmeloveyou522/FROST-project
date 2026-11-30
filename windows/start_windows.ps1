# Starts the FROST measurement server on Windows.
#   - checks that this terminal is running as Administrator (RAMMap needs it)
#   - points the page-cache reset at windows\reset_cache.cmd (RAMMap)
#   - saves traces to data_windows\ (kept apart from the Mac data in data\)
#   - opens the measurement Chrome (own profile, DevTools port 9222)
#
# Run from an Administrator PowerShell:
#   powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
# Start the multi-site collection by itself as soon as Chrome opens (30 rounds):
#   powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1 -Rounds 30
# Server output is also written to windows\out\server.log.

param([int]$Rounds = 0)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
           ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "This terminal is not Administrator. RAMMap cannot reset the cache without it." -ForegroundColor Red
    Write-Host "Open PowerShell with 'Run as administrator' and run this script again."
    exit 1
}

if (-not $env:RAMMAP) { $env:RAMMAP = "C:\tools\RAMMap64.exe" }
if (-not (Test-Path $env:RAMMAP)) {
    Write-Host "RAMMap not found at $env:RAMMAP. Download it from Sysinternals, or set `$env:RAMMAP." -ForegroundColor Red
    exit 1
}
# Accept the Sysinternals EULA once, so RAMMap never stops to show it
New-Item -Path "HKCU:\Software\Sysinternals\RAMMap" -Force | Out-Null
Set-ItemProperty -Path "HKCU:\Software\Sysinternals\RAMMap" -Name EulaAccepted -Value 1 -Type DWord

$env:FROST_CACHE_CMD = Join-Path $root "windows\reset_cache.cmd"
if (-not $env:FROST_DATA_DIR) { $env:FROST_DATA_DIR = "data_windows" }

# Check the reset really empties the file cache before starting
function Get-StandbyGB {
    $m = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    [math]::Round(($m.StandbyCacheNormalPriorityBytes + $m.StandbyCacheReserveBytes + $m.StandbyCacheCoreBytes) / 1GB, 2)
}
$before = Get-StandbyGB
& $env:FROST_CACHE_CMD
if ($LASTEXITCODE -ne 0) { Write-Host "Cache reset failed (exit $LASTEXITCODE)." -ForegroundColor Red; exit 1 }
$after = Get-StandbyGB
Write-Host "Cache reset OK: standby file cache $before GB -> $after GB" -ForegroundColor Green
if ($after -gt 0.5 -and $after -gt $before / 2) {
    Write-Host "Warning: the standby cache barely shrank. Check that RAMMap works on this PC." -ForegroundColor Yellow
}
Write-Host "Traces go to $root\$env:FROST_DATA_DIR"

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
Set-Location $root

# 옛 서버가 포트 8000을 잡고 있으면 종료(재시작을 위해)
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }

# 이미 측정용 Chrome(CDP 9222)이 떠 있으면 재사용, 아니면 새로 띄움
$cdpUp = $false
try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "http://127.0.0.1:9222/json/version" | Out-Null; $cdpUp = $true } catch {}
$serverArgs = @("server.py")
if ($cdpUp) { Write-Host "measurement Chrome already running (CDP 9222) — reusing it" -ForegroundColor Green }
else { $serverArgs += "--launch-browser" }
# 데모 기본: 켜면 바로 MyTunes 데모 페이지가 열린다. -Rounds를 주면 수집 모드(기본 index).
if (-not $cdpUp -and $Rounds -le 0) {
    $serverArgs += @("--open-page", "demo_music.html?reveal=1")
    Write-Host "MyTunes 데모 페이지로 엽니다." -ForegroundColor Cyan
}
if ($Rounds -gt 0) {
    $serverArgs += @("--autostart-rounds", "$Rounds")
    Write-Host "Multi-site collection starts by itself: $Rounds rounds. Don't use the PC until it finishes." -ForegroundColor Cyan
}
$log = Join-Path $root "windows\out\server.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:PYTHONUNBUFFERED = "1"
$ErrorActionPreference = "Continue"   # Flask writes its request log to stderr
& $python @serverArgs 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log
