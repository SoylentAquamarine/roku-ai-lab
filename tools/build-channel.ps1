<#
.SYNOPSIS
  Packages a channel folder (for example channels\hello-ai) into a .zip ready to sideload.
.EXAMPLE
  .\tools\build-channel.ps1 -Channel channels\hello-ai
.NOTES
  Builds the zip with forward-slash paths and the manifest at the root. Windows PowerShell 5.1's
  Compress-Archive can write backslash paths, which a Roku may refuse. Output goes to build\ (not committed).
#>
param([Parameter(Mandatory)][string]$Channel)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$src = (Resolve-Path $Channel).Path
if (-not (Test-Path (Join-Path $src 'manifest'))) { throw "No manifest in $src" }
$repo = Split-Path $PSScriptRoot -Parent
$out = Join-Path $repo 'build'
New-Item -ItemType Directory -Force $out | Out-Null
$zip = Join-Path $out ((Split-Path $src -Leaf) + '.zip')
if (Test-Path $zip) { Remove-Item $zip }
$archive = [IO.Compression.ZipFile]::Open($zip, 'Create')
try {
  Get-ChildItem $src -Recurse -File | ForEach-Object {
    $rel = $_.FullName.Substring($src.Length).TrimStart('\','/') -replace '\\','/'
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $_.FullName, $rel, 'Optimal')
  }
} finally { $archive.Dispose() }
"Built $zip ($((Get-Item $zip).Length) bytes)"
