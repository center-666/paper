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
    Invoke-Trial @("supplement_experiments.py","event_ablation","--workers","$Workers")
    Invoke-Trial @("online_timing.py","bisection")
    Invoke-Trial @("online_timing.py","main")
    foreach ($phase in @("sensitivity_development","sensitivity_confirmation","weakly_unstable")) {
        Invoke-Trial @("supplement_experiments.py",$phase,"--workers","$Workers")
    }
} finally {
    Pop-Location
}
