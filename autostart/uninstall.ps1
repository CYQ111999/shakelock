$ErrorActionPreference = 'Stop'
foreach ($name in @('ShakeLock', 'ShakeLockWatchdog')) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }
}
Write-Output 'UNINSTALLED: ShakeLock scheduled tasks'
