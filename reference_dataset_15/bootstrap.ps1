# Recreate the archive-based Mathlib environment without changing global Git settings.
# Requires elan/lake, curl.exe, tar, and PowerShell. All downloads use official GitHub codeload.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Path vendor, downloads -Force | Out-Null
$taskExpectedHashes = @{}
Get-Content validation/archive_hashes.json -Raw | ConvertFrom-Json | ForEach-Object {
    $taskExpectedHashes[$_.file] = $_.sha256
}
function Get-CheckedArchive([string]$Name, [string]$Url) {
    $taskArchive = Join-Path 'downloads' $Name
    if (!(Test-Path -LiteralPath $taskArchive)) {
        & curl.exe -f -sS -L --connect-timeout 15 --max-time 300 $Url -o $taskArchive
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $Name" }
    }
    $taskDigest = (Get-FileHash -LiteralPath $taskArchive -Algorithm SHA256).Hash
    if ($taskDigest -ne $taskExpectedHashes[$Name]) { throw "Archive hash mismatch: $Name" }
    return $taskArchive
}
$taskMathlibArchive = Get-CheckedArchive 'mathlib4-v4.36.0.tar.gz' 'https://codeload.github.com/leanprover-community/mathlib4/tar.gz/refs/tags/v4.36.0'
if (!(Test-Path 'vendor/mathlib4-4.36.0/lakefile.lean')) {
    & tar -xzf $taskMathlibArchive -C vendor
    if ($LASTEXITCODE -ne 0) { throw 'Mathlib extraction failed' }
}
$taskManifest = Get-Content vendor/mathlib4-4.36.0/lake-manifest.json -Raw | ConvertFrom-Json
foreach ($taskDep in $taskManifest.packages) {
    $taskRepo = $taskDep.url -replace '^https://github.com/', ''
    $taskUrl = "https://codeload.github.com/$taskRepo/tar.gz/$($taskDep.rev)"
    $taskArchive = Get-CheckedArchive "$($taskDep.name).tar.gz" $taskUrl
    $taskDestination = "vendor/$($taskDep.name)"
    if (!(Test-Path (Join-Path $taskDestination $taskDep.configFile))) {
        New-Item -ItemType Directory -Path $taskDestination -Force | Out-Null
        & tar -xzf $taskArchive -C $taskDestination --strip-components=1
        if ($LASTEXITCODE -ne 0) { throw "Extraction failed: $($taskDep.name)" }
    }
}
$taskPreviousNoCache = $env:MATHLIB_NO_CACHE_ON_UPDATE
try {
    $env:MATHLIB_NO_CACHE_ON_UPDATE = '1'
    & lake update
    if ($LASTEXITCODE -ne 0) { throw 'Lake update failed' }
} finally {
    $env:MATHLIB_NO_CACHE_ON_UPDATE = $taskPreviousNoCache
}
& lake build mathlib/cache
if ($LASTEXITCODE -ne 0) { throw 'Cache executable build failed' }
# Run from the unchanged upstream Mathlib directory so its original manifest
# determines cache hashes. Local path overrides contain precisely the locked sources.
& lake env powershell -NoProfile -Command 'Set-Location vendor/mathlib4-4.36.0; & .lake/build/bin/cache.exe get; exit $LASTEXITCODE'
if ($LASTEXITCODE -ne 0) { throw 'Cache download failed' }
# Upstream cache archives store dependency outputs under Mathlib/.lake/packages.
Get-ChildItem vendor/mathlib4-4.36.0/.lake/packages -Directory | ForEach-Object {
    $taskDestination = Join-Path 'vendor' $_.Name
    Copy-Item -LiteralPath (Join-Path $_.FullName '.lake') -Destination $taskDestination -Recurse -Force
}
Write-Output 'Environment ready. Run ./verify.ps1, then python export_dataset.py.'
