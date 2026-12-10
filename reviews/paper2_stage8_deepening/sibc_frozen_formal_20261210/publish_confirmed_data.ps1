[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $branch = (git branch --show-current)
    if ($branch -ne 'paper2-sibc-frozen-formal') { throw 'Unexpected publication branch' }
    $currentCommit = (git rev-parse HEAD)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve working revision' }
    $mustExist = @('data_volumes/manifest.json','results/tables/paired_method_increments.csv','results/tables/healthy_discordances.csv','results/tables/supplement_input_hashes.csv','results/timing_main/summary.json','results/timing_bisection/summary.json','acceptance.md')
    foreach ($path in $mustExist) {
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing evidence: $path" }
    }
    & uv run --offline --python 3.15 python -B restore_data.py
    if ($LASTEXITCODE -ne 0) { throw 'Data volume verification failed' }
    $volumePaths = @(Get-ChildItem -LiteralPath 'data_volumes' -Filter 'formal_data_*.zip' | ForEach-Object { 'data_volumes/' + $_.Name })
    $paths = @('acceptance.md','results/tables','results/timing_main/summary.json','results/timing_main/memory_profile.json','results/timing_bisection/summary.json','data_volumes/manifest.json') + $volumePaths
    & git add -f -- @paths
    if ($LASTEXITCODE -ne 0) { throw 'Data staging failed' }
    & git diff --quiet HEAD -- @paths
    if ($LASTEXITCODE -eq 1) {
        & git commit --only -m 'Publish complete registered SIBC experiments, paired statistics, timing and verified data volumes' -- @paths
        if ($LASTEXITCODE -ne 0) { throw 'Scoped data commit failed' }
    }
    & git push origin HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Data push failed' }
    $local = (git rev-parse HEAD)
    $remote = ((git ls-remote origin ('refs/heads/' + $branch)) -split '\s+')[0]
    if ($local -ne $remote) { throw 'Remote revision differs from result commit' }
    Write-Output "Verified data revision $remote"
} finally {
    Pop-Location
}
