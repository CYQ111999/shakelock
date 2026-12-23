$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'ShakeLock.exe'
$watch = Join-Path $PSScriptRoot 'watchdog.ps1'
if (!(Test-Path -LiteralPath $exe)) { throw "Missing ShakeLock.exe next to autostart/: $exe" }

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$logon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
Register-ScheduledTask -TaskName 'ShakeLock' -Action (New-ScheduledTaskAction -Execute $exe) -Trigger $logon -Settings $settings -Description 'ShakeLock: hover right edge to pin windows (auto-start at logon)' -Force | Out-Null

$wsettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 2) -MultipleInstances IgnoreNew
$wtrigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Days 3650)
$waction = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$watch`""
Register-ScheduledTask -TaskName 'ShakeLockWatchdog' -Action $waction -Trigger $wtrigger -Settings $wsettings -Description 'ShakeLock: restart automatically if the process exits unexpectedly' -Force | Out-Null

Start-ScheduledTask -TaskName 'ShakeLock'
Write-Output 'INSTALLED: ShakeLock (at logon) + ShakeLockWatchdog (every 5 min)'
