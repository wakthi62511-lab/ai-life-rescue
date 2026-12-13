# AI LIFE RESCUE owner Windows validation (localhost only)
# Works from ANY folder: all paths are absolute via $PSScriptRoot.
param([switch]$Quick, [switch]$Benchmark)
$ErrorActionPreference = "Continue"
$ProjectDir = $PSScriptRoot
if (-not (Test-Path (Join-Path $ProjectDir "validate_windows.py"))) {
    $nested = Join-Path $ProjectDir "ai-life-rescue"
    if (Test-Path (Join-Path $nested "validate_windows.py")) { $ProjectDir = $nested }
}
$Validator = Join-Path $ProjectDir "validate_windows.py"
if (-not (Test-Path $Validator)) {
    Write-Host "[ERROR] validate_windows.py not found next to this script: $ProjectDir" -ForegroundColor Red
    Write-Host "Re-extract the full zip, then double-click RUN-VALIDATION.bat inside it."
    exit 1
}
Set-Location $ProjectDir
Write-Host "Project folder: $ProjectDir"
Write-Host "App http://127.0.0.1:8000  Ollama http://127.0.0.1:11434"
# Python: project .venv first, then py launcher, then python.
$VenvPy = Join-Path $ProjectDir ".venv\Scripts\python.exe"
if (Test-Path $VenvPy) { $Py = @($VenvPy) }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $Py = @("py", "-3") }
elseif (Get-Command python -ErrorAction SilentlyContinue) { $Py = @("python") }
else {
    Write-Host "[ERROR] Python not found. Run setup-and-run.bat first." -ForegroundColor Red
    exit 1
}
Write-Host "Python: $($Py -join ' ')"
if ($Py.Count -gt 1) { & $Py[0] $Py[1] --version } else { & $Py[0] --version }
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama --version; ollama list; ollama ps
} else {
    Write-Host "[WARNING] ollama command not found - install/start Ollama." -ForegroundColor Yellow
}
try {
    $tags = Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 5
    $names = @($tags.models | ForEach-Object { $_.name })
    Write-Host "Ollama models: $($names -join ', ')"
    if ($names -notcontains "llama3.2:3b") { Write-Host "[WARNING] llama3.2:3b missing. Run: ollama pull llama3.2:3b" -ForegroundColor Yellow }
} catch {
    Write-Host "[WARNING] Ollama API not reachable - open the Ollama app." -ForegroundColor Yellow
}
$argsList = @($Validator)
if ($Benchmark) { $argsList += "--benchmark" }
elseif ($Quick) { $argsList += "--quick" }
else {
    $bench = Read-Host "Run full 50-prompt benchmark too? Long. Y/N (Enter = quick only)"
    if ($bench -eq "Y") { $argsList += "--benchmark" } else { $argsList += "--quick" }
}
if ($Py.Count -gt 1) { & $Py[0] $Py[1] $argsList } else { & $Py[0] $argsList }
$rc = $LASTEXITCODE
$results = Join-Path $ProjectDir "validation-results.json"
if (Test-Path $results) { Write-Host "Done. Send this file back: $results (no password inside)." }
else { Write-Host "[WARNING] No results file at $results - read errors above." -ForegroundColor Yellow }
exit $rc
