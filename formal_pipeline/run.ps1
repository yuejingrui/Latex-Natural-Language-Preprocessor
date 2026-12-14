param(
    [string[]]$Ids = @(),
    [int]$Timeout = 1200,
    [switch]$NoUnfold
)
$ErrorActionPreference = 'Stop'
$taskArguments = @((Join-Path $PSScriptRoot 'run_pipeline.py'), '--timeout', "$Timeout")
if ($Ids.Count -gt 0) { $taskArguments += @('--ids') + $Ids }
if ($NoUnfold) { $taskArguments += '--unfold' }
& python @taskArguments
exit $LASTEXITCODE
