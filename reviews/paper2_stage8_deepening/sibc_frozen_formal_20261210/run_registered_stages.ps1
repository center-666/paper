[CmdletBinding()]
param([ValidateRange(1,16)][int]$Workers = 14)
$ErrorActionPreference = "Stop"
Push-Location -LiteralPath $PSScriptRoot
try {
    function Invoke-Trial([string[]]$TrialArgs) {
        & uv run --offline --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 --with python-flint==0.9.0 python -B @TrialArgs
        if ($LASTEXITCODE -ne 0) { throw "Trial failed: $($TrialArgs -join ' ') ($LASTEXITCODE)" }
    }
    Invoke-Trial @("formal_experiment.py","--workers","$Workers")
    Invoke-Trial @("summarize_formal.py")
    Invoke-Trial @("audit_actions.py","--workers","$Workers")
    Invoke-Trial @("paired_increment.py")
    Invoke-Trial @("supplement_experiments.py","event_ablation","--workers","$Workers")
    $timingDir = Join-Path $PSScriptRoot 'results/timing_main'
    [void][IO.Directory]::CreateDirectory($timingDir)
    $platform = Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
    $loadBefore = Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.PercentProcessorTime -gt 0 -and $_.Name -notin @('_Total','Idle') } | Select-Object Name,PercentProcessorTime
    [pscustomobject]@{cpu=$platform; observed_before=$loadBefore; start_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $timingDir 'platform_before.json') -Encoding UTF8
    Invoke-Trial @("online_timing.py","bisection")
    Invoke-Trial @("online_timing.py","main")
    $loadAfter = Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.PercentProcessorTime -gt 0 -and $_.Name -notin @('_Total','Idle') } | Select-Object Name,PercentProcessorTime
    [pscustomobject]@{observed_after=$loadAfter; end_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $timingDir 'platform_after.json') -Encoding UTF8
    Invoke-Trial @("memory_profile.py")
    foreach ($phase in @("sensitivity_development","sensitivity_confirmation","weakly_unstable")) {
        Invoke-Trial @("supplement_experiments.py",$phase,"--workers","$Workers")
    }
    Invoke-Trial @("summarize_supplement.py")
    Invoke-Trial @("acceptance_report.py")
    Invoke-Trial @("archive_data.py")
    if ((git rev-parse --show-toplevel) -and ((git branch --show-current) -eq 'paper2-sibc-frozen-formal') -and $env:SIBC_PUBLISH_CONFIRMED_DATA -eq '1') {
        & .\publish_confirmed_data.ps1
    }
    Invoke-Trial @("assemble_manuscript.py")
    & uv run --offline --python 3.15 --with matplotlib==3.11.2 --with numpy==2.5.5 python -B make_figures.py
    if ($LASTEXITCODE -ne 0) { throw "Figure build failed" }
    & uv run --offline --python 3.15 --with pypandoc-binary==1.17 --with python-docx==1.2.0 python -B render_manuscript.py
    if ($LASTEXITCODE -ne 0) { throw "Document build failed" }
    & uv run --offline --python 3.15 --with pymupdf==1.28.2 python -B audit_figure_bounds.py manuscript submission
    if ($LASTEXITCODE -ne 0) { throw "Figure boundary audit failed" }
} finally {
    Pop-Location
}
