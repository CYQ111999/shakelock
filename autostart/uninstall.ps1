$ErrorActionPreference = 'Stop'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
if (Get-ItemProperty -Path $runKey -Name 'ShakeLock' -ErrorAction SilentlyContinue) {
    Remove-ItemProperty -Path $runKey -Name 'ShakeLock' -ErrorAction SilentlyContinue
}
foreach ($name in @('ShakeLock', 'ShakeLockWatchdog')) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }
}
Write-Output 'UNINSTALLED: HKCU Run entry and ShakeLock scheduled tasks'
