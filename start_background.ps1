$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$LogDir = Join-Path $Root 'logs'
$PidFile = Join-Path $LogDir 'campaign_manager.pid'
$StdoutLog = Join-Path $LogDir 'stdout.log'
$StderrLog = Join-Path $LogDir 'stderr.log'
$PortOutput = & $Python -c "import yaml; from pathlib import Path; p=Path('config/app_config.yaml'); c=yaml.safe_load(p.read_text()) or {}; q=Path('config/app_config.local.yaml'); c.update(yaml.safe_load(q.read_text()) or {} if q.exists() else {}); print(c.get('port',8001))"
$Port = [int]$PortOutput

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Virtual environment not found. Run install_windows.bat first. Expected: $Python"
}
if (-not (Test-Path -LiteralPath $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
}

# Avoid launching a second copy when the PID file still identifies this app.
if (Test-Path -LiteralPath $PidFile) {
    $SavedPid = 0
    [int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(), [ref]$SavedPid) | Out-Null
    if ($SavedPid -gt 0) {
        $Existing = Get-CimInstance Win32_Process -Filter "ProcessId = $SavedPid" -ErrorAction SilentlyContinue
        if ($Existing -and $Existing.CommandLine -match 'uvicorn app\.main:app') {
            Write-Output "Campaign Manager is already running (PID $SavedPid)."
            exit 0
        }
    }
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

# A previous process may be running without a PID file. Refuse to silently collide on the port.
$PortInUse = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($PortInUse) {
    throw "Port $Port is already in use. Check the existing service or change the port in this script and the tutorial."
}

$Arguments = @('run_server.py')
$Process = Start-Process -FilePath $Python `
    -ArgumentList $Arguments `
    -WorkingDirectory $Root `
    -WindowStyle Hidden `
    -RedirectStandardOutput $StdoutLog `
    -RedirectStandardError $StderrLog `
    -PassThru

Set-Content -LiteralPath $PidFile -Value $Process.Id -Encoding ASCII
Start-Sleep -Seconds 2
$Process.Refresh()
if ($Process.HasExited) {
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    throw "Campaign Manager exited during startup. Inspect logs\stderr.log and logs\stdout.log."
}
Write-Output "Campaign Manager started in the background. PID: $($Process.Id)"
Write-Output "Open http://localhost:$Port/"
Write-Output "Logs: $LogDir"
