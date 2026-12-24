$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'ShakeLock.exe'
if (!(Test-Path -LiteralPath $exe)) { throw "Missing ShakeLock.exe next to autostart/: $exe" }

# Logon auto-start via HKCU Run (the same mechanism used by DeskPins):
# Explorer launches the GUI-subsystem exe directly, with no console window and
# no scheduled-task job object that could terminate it when a shell closes.
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
New-ItemProperty -Path $runKey -Name 'ShakeLock' -PropertyType String -Value "`"$exe`"" -Force | Out-Null

# Remove the legacy AtLogOn scheduled task; HKCU Run replaces it.
if (Get-ScheduledTask -TaskName 'ShakeLock' -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName 'ShakeLock' -Confirm:$false
}

# Self-healing watchdog: run the GUI-subsystem exe directly with --watchdog.
# No powershell.exe / conhost is spawned, so there is no console black flash.
# No short ExecutionTimeLimit: the task launches the persistent GUI exe directly,
# so a 2-minute limit would kill the running instance (LastTaskResult 0x41306).
$wsettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
$wtrigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Days 3650)
$waction = New-ScheduledTaskAction -Execute $exe -Argument '--watchdog'
Register-ScheduledTask -TaskName 'ShakeLockWatchdog' -Action $waction -Trigger $wtrigger -Settings $wsettings -Description 'ShakeLock: restart automatically if the process exits unexpectedly' -Force | Out-Null

Start-Process -FilePath $exe -WindowStyle Hidden
Write-Output 'INSTALLED: HKCU Run (logon) + ShakeLockWatchdog (every 5 min)'
