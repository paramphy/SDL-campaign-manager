$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $Root 'logs\campaign_manager.pid'
if (-not (Test-Path -LiteralPath $PidFile)) {
    Write-Output 'No Campaign Manager PID file was found.'
    exit 0
}
$SavedPid = 0
[int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(), [ref]$SavedPid) | Out-Null
if ($SavedPid -le 0) {
    throw "PID file is invalid. Inspect $PidFile before removing it."
}
$Existing = Get-CimInstance Win32_Process -Filter "ProcessId = $SavedPid" -ErrorAction SilentlyContinue
if (-not $Existing) {
    Remove-Item -LiteralPath $PidFile -Force
    Write-Output 'The saved process has already exited; removed stale PID file.'
    exit 0
}
if ($Existing.CommandLine -notmatch 'run_server\.py') {
    throw "PID $SavedPid belongs to another process. PID file was kept; refusing to stop it."
}
Stop-Process -Id $SavedPid -Force
Wait-Process -Id $SavedPid -Timeout 10 -ErrorAction SilentlyContinue
$StillRunning = Get-Process -Id $SavedPid -ErrorAction SilentlyContinue
if ($StillRunning) {
    throw "Campaign Manager PID $SavedPid is still running. PID file was kept."
}
Remove-Item -LiteralPath $PidFile -Force
Write-Output "Stopped Campaign Manager (PID $SavedPid)."
