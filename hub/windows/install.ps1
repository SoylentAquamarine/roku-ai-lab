<#
.SYNOPSIS
  Installs roku-ai-hub on Windows 10/11.  *** UNTESTED: written 2026-12-19, never run yet. ***
  Please report what works and what doesn't (docs/findings.md).
.DESCRIPTION
  Copies the hub to C:\roku-ai-hub (or -HubBase), makes a Python virtual environment, installs Playwright and
  Chromium for the remote browser, and creates Windows scheduled tasks:
    roku-ai-hub server   at startup   hub_server.py on port 8090 (TV screens, buttons, setup page)
    roku-ai-hub browser  at startup   browser_service.py on 127.0.0.1:8091 (remote web browser)
    roku-ai-hub status   every minute update_status.py (rebuilds the TV screens)
  Also opens TCP port 8090 in Windows Firewall for the Private (home) network profile only.
  Not on Windows yet: UPS monitoring (it reads Linux /dev/hidraw). Website previews need Firefox + ImageMagick.
.EXAMPLE
  # In PowerShell as Administrator, from the repo folder:
  powershell -ExecutionPolicy Bypass -File hub\windows\install.ps1
#>
param(
  [string]$HubBase = 'C:\roku-ai-hub',
  [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { throw 'Run PowerShell as Administrator.' }
$src = Split-Path $PSScriptRoot -Parent
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py -or $py -like '*WindowsApps*') { throw 'Install Python 3.9+ from python.org first (tick "Add python.exe to PATH").' }

"Installing roku-ai-hub to $HubBase"
foreach ($d in 'bin','actions','state\ups','www\roku','www\setup','www\play') { New-Item -ItemType Directory -Force (Join-Path $HubBase $d) | Out-Null }
Copy-Item "$src\*.py", "$src\ups\*.py", "$src\browser\*.py" (Join-Path $HubBase 'bin') -Force
Copy-Item "$src\actions\*.py" (Join-Path $HubBase 'actions') -Force
Copy-Item "$src\web\setup\*" (Join-Path $HubBase 'www\setup') -Force
Copy-Item "$src\web\play\*" (Join-Path $HubBase 'www\play') -Force
Copy-Item "$src\web\cards" (Join-Path $HubBase 'www') -Recurse -Force
Copy-Item "$src\web\sounds" (Join-Path $HubBase 'www') -Recurse -Force
# The TV screens: packaged as a component library that the Roku AI Hub app downloads from the hub
& $py "$src\build_lib.py" "$src\..\channels\roku-ai-ui" (Join-Path $HubBase 'www\roku') "$src\..\channels\roku-ai-shell"
$cfg = Join-Path $HubBase 'config.json'
if (-not (Test-Path $cfg)) { Copy-Item "$src\config.example.json" $cfg; "Edit $cfg, or open http://localhost:8090/setup/ after install." }

$venv = Join-Path $HubBase 'venv'
if (-not (Test-Path "$venv\Scripts\python.exe")) { & $py -m venv $venv }
$vpy = "$venv\Scripts\python.exe"
if (-not $NoBrowser) {
  & $vpy -m pip install -q --upgrade pip -r "$src\requirements.txt"
  $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $HubBase 'pw-browsers'
  & "$venv\Scripts\playwright.exe" install chromium
}

function Add-HubTask($name, $script, $trigger) {
  # Each task runs a small cmd line so it can set HUB_BASE and the Playwright path first.
  $cmd = "set HUB_BASE=$HubBase&& set PLAYWRIGHT_BROWSERS_PATH=$HubBase\pw-browsers&& `"$vpy`" `"$HubBase\bin\$script`""
  $action = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c $cmd" -WorkingDirectory $HubBase
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -User 'SYSTEM' -RunLevel Highest -Force | Out-Null
  "  scheduled task: $name"
}
Add-HubTask 'roku-ai-hub server' 'hub_server.py' (New-ScheduledTaskTrigger -AtStartup)
if (-not $NoBrowser) { Add-HubTask 'roku-ai-hub browser' 'browser_service.py' (New-ScheduledTaskTrigger -AtStartup) }
$every = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1)
Add-HubTask 'roku-ai-hub status' 'update_status.py' $every

if (-not (Get-NetFirewallRule -DisplayName 'roku-ai-hub 8090' -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName 'roku-ai-hub 8090' -Direction Inbound -Protocol TCP -LocalPort 8090 -Action Allow -Profile Private | Out-Null
}
Start-ScheduledTask 'roku-ai-hub server'
if (-not $NoBrowser) { Start-ScheduledTask 'roku-ai-hub browser' }
Start-ScheduledTask 'roku-ai-hub status'
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -in 'Dhcp','Manual' -and $_.IPAddress -notlike '169.*' } | Select-Object -First 1).IPAddress
"Done. Setup page: http://${ip}:8090/setup/   (make sure your network is set to Private in Windows settings)"
"Point the TV app at it:  POST http://ROKU_IP:8060/launch/dev?server=http://${ip}:8090&screen=default"
