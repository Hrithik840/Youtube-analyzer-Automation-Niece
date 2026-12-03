# ──────────────────────────────────────────────────────────────
# YouTube AI Niche Analyzer — Windows Task Scheduler Setup
# ──────────────────────────────────────────────────────────────
# This script creates a Windows Scheduled Task that:
#   1. Runs daily at 2:00 PM IST (Indian Standard Time)
#   2. Runs on user login (catches up if laptop was off at 2 PM)
#   3. Uses "StartWhenAvailable" so missed runs execute ASAP
#   4. Never sends duplicate reports (handled by scheduler.py)
# ──────────────────────────────────────────────────────────────

$ErrorActionPreference = "Stop"

# ─── Configuration ───────────────────────────────────────────
$TaskName = "YouTubeAnalyzer_DailyReport"
$TaskDescription = "YouTube AI Niche Analyzer - Sends daily report at 2:00 PM IST. If laptop is off, sends on next boot."
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# ─── Find Python (try multiple methods) ─────────────────────
$PythonPath = $null

# Method 1: py launcher (most reliable on Windows)
$pyLauncher = (Get-Command py -ErrorAction SilentlyContinue)
if ($pyLauncher) {
    # Get the actual Python path that py points to
    $PythonPath = (& py -c "import sys; print(sys.executable)" 2>$null)
    if (-not $PythonPath -or -not (Test-Path $PythonPath)) {
        $PythonPath = $pyLauncher.Source
    }
}

# Method 2: python on PATH (skip Windows Store alias)
if (-not $PythonPath) {
    $pythonCmd = (Get-Command python -ErrorAction SilentlyContinue)
    if ($pythonCmd -and $pythonCmd.Source -notlike "*WindowsApps*") {
        $PythonPath = $pythonCmd.Source
    }
}

# Method 3: python3 on PATH
if (-not $PythonPath) {
    $python3Cmd = (Get-Command python3 -ErrorAction SilentlyContinue)
    if ($python3Cmd -and $python3Cmd.Source -notlike "*WindowsApps*") {
        $PythonPath = $python3Cmd.Source
    }
}

# Method 4: Common install locations
if (-not $PythonPath) {
    $commonPaths = @(
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
        "C:\Python313\python.exe",
        "C:\Python312\python.exe",
        "C:\Python311\python.exe"
    )
    foreach ($p in $commonPaths) {
        if (Test-Path $p) {
            $PythonPath = $p
            break
        }
    }
}

if (-not $PythonPath) {
    Write-Host "❌ Python not found! Please install Python first." -ForegroundColor Red
    Write-Host "   Download from: https://www.python.org/downloads/" -ForegroundColor Yellow
    Write-Host "   ⚠  During install, CHECK 'Add Python to PATH'" -ForegroundColor Yellow
    exit 1
}

$SchedulerScript = Join-Path $ProjectDir "scheduler.py"

if (-not (Test-Path $SchedulerScript)) {
    Write-Host "❌ scheduler.py not found at $SchedulerScript" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "┌──────────────────────────────────────────────────────────┐" -ForegroundColor Cyan
Write-Host "│  🔧 YouTube Analyzer — Windows Task Scheduler Setup     │" -ForegroundColor Cyan
Write-Host "├──────────────────────────────────────────────────────────┤" -ForegroundColor Cyan
Write-Host "│  Python:    $PythonPath" -ForegroundColor White
Write-Host "│  Script:    $SchedulerScript" -ForegroundColor White
Write-Host "│  Project:   $ProjectDir" -ForegroundColor White
Write-Host "│  Schedule:  Daily at 2:00 PM IST + On Login" -ForegroundColor Yellow
Write-Host "└──────────────────────────────────────────────────────────┘" -ForegroundColor Cyan
Write-Host ""

# ─── Remove existing task if present ─────────────────────────
$existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existingTask) {
    Write-Host "🗑  Removing existing task '$TaskName'..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

# ─── Create the action ──────────────────────────────────────
$Action = New-ScheduledTaskAction `
    -Execute $PythonPath `
    -Argument "`"$SchedulerScript`"" `
    -WorkingDirectory $ProjectDir

# ─── Create triggers ────────────────────────────────────────

# Trigger 1: Daily at 2:00 PM IST
# Windows Task Scheduler uses the system's local timezone.
# We create the trigger at 2:00 PM — if the system is set to IST, this is correct.
# If the system is in a different timezone, we calculate the equivalent local time.

# Calculate 2:00 PM IST in local system time
$istOffset = [TimeSpan]::new(5, 30, 0)            # IST = UTC+5:30
$localOffset = [DateTimeOffset]::Now.Offset         # System's UTC offset
$diffMinutes = ($localOffset - $istOffset).TotalMinutes

# 2:00 PM IST = 14:00 IST. Convert to local:
$localHour = 14 + [Math]::Floor($diffMinutes / 60)
$localMinute = 0 + ($diffMinutes % 60)

# Handle minute overflow
if ($localMinute -lt 0) {
    $localMinute += 60
    $localHour -= 1
}
if ($localMinute -ge 60) {
    $localMinute -= 60
    $localHour += 1
}

# Handle day wraparound
if ($localHour -lt 0) { $localHour += 24 }
if ($localHour -ge 24) { $localHour -= 24 }

$triggerTime = "{0:D2}:{1:D2}" -f [int]$localHour, [int]$localMinute
Write-Host "🕐 2:00 PM IST = $triggerTime in your local timezone ($(Get-TimeZone | Select-Object -ExpandProperty Id))" -ForegroundColor Green

$TriggerDaily = New-ScheduledTaskTrigger -Daily -At $triggerTime

# Trigger 2: At user logon (catch-up for missed runs)
$TriggerLogon = New-ScheduledTaskTrigger -AtLogOn

# ─── Task settings ──────────────────────────────────────────
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

# StartWhenAvailable = TRUE is the KEY setting!
# It means: if the task was scheduled but the computer was OFF,
# Windows will run it as soon as the computer is back on.

# ─── Register the task ──────────────────────────────────────
try {
    Register-ScheduledTask `
        -TaskName $TaskName `
        -Description $TaskDescription `
        -Action $Action `
        -Trigger @($TriggerDaily, $TriggerLogon) `
        -Settings $Settings `
        -RunLevel Limited `
        -ErrorAction Stop | Out-Null

    # ─── Verify it was actually created ──────────────────────────
    $verifyTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if (-not $verifyTask) {
        Write-Host "❌ Task registration appeared to succeed but task not found!" -ForegroundColor Red
        Write-Host "   Try running this script as Administrator." -ForegroundColor Yellow
        exit 1
    }

    Write-Host ""
    Write-Host "✅ Task '$TaskName' created and VERIFIED successfully!" -ForegroundColor Green
    Write-Host "   Task State: $($verifyTask.State)" -ForegroundColor Green
    Write-Host ""
    Write-Host "   How it works:" -ForegroundColor White
    Write-Host "   ┌────────────────────────────────────────────────────────┐" -ForegroundColor DarkGray
    Write-Host "   │ Laptop ON at 2 PM IST  → Report sent at 2:00 PM     │" -ForegroundColor White
    Write-Host "   │ Laptop OFF at 2 PM     → Report sent on next boot   │" -ForegroundColor White
    Write-Host "   │ Multiple boots in a day → Only 1 report (no dupes)  │" -ForegroundColor White
    Write-Host "   └────────────────────────────────────────────────────────┘" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "   Useful commands:" -ForegroundColor Yellow
    Write-Host "   • View task:    Get-ScheduledTask -TaskName '$TaskName'"
    Write-Host "   • Run now:      python `"$SchedulerScript`" --force"
    Write-Host "   • Check logs:   Get-Content `"$ProjectDir\scheduler.log`" -Tail 30"
    Write-Host "   • Delete task:  Unregister-ScheduledTask -TaskName '$TaskName'"
    Write-Host ""
} catch {
    Write-Host ""
    Write-Host "❌ Failed to register scheduled task!" -ForegroundColor Red
    Write-Host "   Error: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "   Common fixes:" -ForegroundColor Yellow
    Write-Host "   1. Run SETUP_CLICK_ME.bat as Administrator (right-click -> Run as admin)"
    Write-Host "   2. Check if Task Scheduler service is running:"
    Write-Host "      Get-Service Schedule | Select-Object Status"
    Write-Host "   3. Try restarting the Task Scheduler service:"
    Write-Host "      Restart-Service Schedule"
    Write-Host ""
    exit 1
}

