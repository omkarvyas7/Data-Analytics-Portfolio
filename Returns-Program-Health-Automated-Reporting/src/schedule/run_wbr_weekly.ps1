# EXAMPLE ONLY. Never run from a scheduler.
# Weekly WBR wrapper (meant to be called by Windows Task Scheduler every Monday 06:00).
# Computes last week's Monday, rebuilds the database from the latest raw files, runs the WBR,
# logs output, and exits non-zero on failure so the task shows "Last Run Result" != 0.
param(
    [string]$RepoRoot = (Resolve-Path "$PSScriptRoot\..\.."),
    [string]$Python = "$RepoRoot\.venv\Scripts\python.exe"
)
$ErrorActionPreference = "Stop"
$today = Get-Date
$daysSinceMonday = ([int]$today.DayOfWeek + 6) % 7
$week = $today.AddDays(-$daysSinceMonday - 7).ToString("yyyy-MM-dd")   # Monday of the week that just ended
$logDir = Join-Path $RepoRoot "reports\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "wbr_$week.log"

# Windows PowerShell 5.1 turns a native command's stderr into a terminating error when
# ErrorActionPreference is Stop, so relax it for this call and write every line to the log.
$ErrorActionPreference = "Continue"
& $Python "$RepoRoot\src\run_wbr.py" --week $week --rebuild 2>&1 | ForEach-Object { "$_" } | Add-Content -Path $log
$code = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($code -ne 0) {
    Add-Content -Path $log -Value "FAILED with exit code $code"
    exit $code
}
Add-Content $log "OK: excel\Returns_WBR_$week.xlsx and reports\WBR_$week.pdf written"
