$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Path 'validation', '.lake/build/lib/lean/ReferenceDataset15' -Force | Out-Null
$taskOrder = @('Geometry', 'Forms', 'Quantum', 'Algebra', 'Tor', 'Analysis')
$taskResults = @()
foreach ($taskName in $taskOrder) {
    $taskSource = "ReferenceDataset15/$taskName.lean"
    $taskLog = "validation/$taskName.log"
    $taskOutput = & lake env lean -o ".lake/build/lib/lean/ReferenceDataset15/$taskName.olean" $taskSource 2>&1
    $taskExit = $LASTEXITCODE
    $taskOutput | Set-Content -LiteralPath $taskLog -Encoding utf8
    $taskResults += [ordered]@{file=$taskSource; exit_code=$taskExit; log=$taskLog}
    Write-Output "$taskName : exit $taskExit"
    if ($taskExit -ne 0) {
        $taskResults | ConvertTo-Json -Depth 5 | Set-Content validation/results.json -Encoding utf8
        throw "Lean check failed: $taskSource; see $taskLog"
    }
}
$taskOutput = & lake env lean -o '.lake/build/lib/lean/ReferenceDataset15.olean' ReferenceDataset15.lean 2>&1
$taskExit = $LASTEXITCODE
Set-Content validation/All.log -Value ($taskOutput -join "`n") -Encoding utf8
$taskResults += [ordered]@{file='ReferenceDataset15.lean';exit_code=$taskExit;log='validation/All.log'}
$taskResults | ConvertTo-Json -Depth 5 | Set-Content validation/results.json -Encoding utf8
if ($taskExit -ne 0) { throw 'Aggregate check failed; see validation/All.log' }
$taskHashes = Get-ChildItem ReferenceDataset15 -Filter '*.lean' | ForEach-Object {
    $taskHash = Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256
    [ordered]@{file="ReferenceDataset15/$($_.Name)"; sha256=$taskHash.Hash}
}
$taskHashes | ConvertTo-Json | Set-Content validation/source_hashes.json -Encoding utf8
Write-Output 'All files elaborated successfully. Explicit sorry proof obligations remain.'
