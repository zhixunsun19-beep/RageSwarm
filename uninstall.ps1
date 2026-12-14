#Requires -Version 7
param([switch]$DryRun, [switch]$CodexOnly, [switch]$CursorOnly)
$ErrorActionPreference = 'Stop'
$options = @()
if ($DryRun) { $options += '--dry-run' }
if ($CodexOnly) { $options += '--codex-only' }
if ($CursorOnly) { $options += '--cursor-only' }
& python -I -B (Join-Path $PSScriptRoot 'scripts/manage_install.py') uninstall @options
if ($LASTEXITCODE -ne 0) { throw 'RageSwarm uninstall failed' }
