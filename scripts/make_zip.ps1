#Requires -Version 7
param(
    [string]$OutDir = ""
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not $OutDir) { $OutDir = Join-Path $Root 'dist' }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = Join-Path $OutDir "RageSwarm-$stamp.zip"
$stage = Join-Path $env:TEMP "rageswarm-zip-$stamp"
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force -Path $stage | Out-Null

$excludeDirNames = @('__pycache__', '.git', 'node_modules', '.venv', 'venv')
Get-ChildItem -LiteralPath $Root -Force | ForEach-Object {
    if ($_.Name -in @('dist', '.git')) { return }
    if ($_.PSIsContainer -and $_.Name -in $excludeDirNames) { return }
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stage $_.Name) -Recurse -Force
}
Get-ChildItem -LiteralPath $stage -Recurse -Directory -Filter '__pycache__' |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $stage -Recurse -File -Filter '*.pyc' |
    Remove-Item -Force -ErrorAction SilentlyContinue

if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -CompressionLevel Optimal
Remove-Item -Recurse -Force $stage
Write-Output $zip
(Get-Item $zip).Length
