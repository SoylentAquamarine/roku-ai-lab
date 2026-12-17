<#
.SYNOPSIS
  Installs (sideloads) a channel .zip on a Roku in developer mode, then opens it.
.EXAMPLE
  .\tools\sideload.ps1 -Roku ROKU_IP -Zip build\hello-ai.zip
.NOTES
  curl asks for the developer password ("rokudev" user) in this window. It's never stored or logged.
  Uses curl.exe (built into Windows 10/11) because the Roku's installer page uses digest sign-in.
#>
param(
  [Parameter(Mandatory)][string]$Roku,
  [Parameter(Mandatory)][string]$Zip
)
$ErrorActionPreference = 'Stop'
$zipPath = (Resolve-Path $Zip).Path
"Installing $zipPath on $Roku ..."
$html = curl.exe -s --digest -u rokudev -F "mysubmit=Install" -F "archive=@$zipPath" "http://$Roku/plugin_install"
if ($LASTEXITCODE -ne 0) { throw "curl failed (exit $LASTEXITCODE). Is the Roku on and in developer mode?" }
$msgs = [regex]::Matches(($html -join "`n"), '<font color="red">(.*?)</font>|"text":"(.*?)"') | ForEach-Object { ($_.Groups[1].Value + $_.Groups[2].Value).Trim() } | Where-Object { $_ }
if ($msgs) { "Roku says: " + ($msgs -join ' | ') }
if (($html -join ' ') -match '401|Unauthorized') { throw 'Wrong password (HTTP 401).' }
Start-Sleep -Seconds 2
"Opening the channel ..."
Invoke-WebRequest -Method Post "http://${Roku}:8060/launch/dev" -UseBasicParsing | Out-Null
Start-Sleep -Seconds 3
[xml]$a = (Invoke-WebRequest "http://${Roku}:8060/query/active-app" -UseBasicParsing).Content
"On screen now: $($a.'active-app'.app.'#text') (id: $($a.'active-app'.app.id))"
