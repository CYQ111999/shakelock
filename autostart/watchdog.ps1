$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'ShakeLock.exe'
$flag = Join-Path $root 'ShakeLock.user-exit'

if (!(Test-Path -LiteralPath $exe)) { exit 1 }
# User deliberately exited via the tray menu: do not resurrect.
if (Test-Path -LiteralPath $flag) { exit 0 }
if (Get-Process -Name 'ShakeLock' -ErrorAction SilentlyContinue) { exit 0 }
Start-Process -FilePath $exe -WindowStyle Hidden
