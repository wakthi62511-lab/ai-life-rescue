# AI Life Rescue - finds project, runs QUICK validation. Safe: never overwrites
# an existing project/database. Prefer double-clicking RUN-VALIDATION.bat.
$ErrorActionPreference = 'Continue'
Write-Host "Searching for AI Life Rescue..." -ForegroundColor Cyan
$found = $null
# 1) Same folder as this script, then nested subfolder.
foreach ($cand in @($PSScriptRoot, (Join-Path $PSScriptRoot "ai-life-rescue"))) {
    if ($cand -and (Test-Path (Join-Path $cand "validate_windows.py"))) { $found = $cand; break }
}
# 2) Shallow search in common folders (depth-limited, newest first).
if (-not $found) {
    $roots = @("$env:USERPROFILE\Downloads", "$env:USERPROFILE\Desktop",
               "$env:USERPROFILE\Documents", $env:USERPROFILE)
    $hits = @()
    foreach ($r in $roots) {
        if (Test-Path $r) {
            $hits += Get-ChildItem $r -Recurse -Depth 3 -Filter "validate_windows.py" -ErrorAction SilentlyContinue
        }
    }
    $hit = $hits | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($hit) { $found = $hit.DirectoryName }
}
# 3) Zip present but not extracted: extract to a NEW folder, never over existing.
if (-not $found) {
    $roots = @("$env:USERPROFILE\Downloads", "$env:USERPROFILE\Desktop", "$env:USERPROFILE\Documents")
    $zip = $null
    foreach ($r in $roots) {
        if (Test-Path $r) {
            $z = Get-ChildItem $r -Filter "ai-life-rescue.zip" -ErrorAction SilentlyContinue |
                 Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if ($z) { $zip = $z.FullName; break }
        }
    }
    if ($zip) {
        $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
        $dest = "$env:USERPROFILE\ai-life-rescue-$stamp"
        Write-Host "Found zip: $zip"
        Write-Host "Extracting to NEW folder (existing data untouched): $dest"
        Expand-Archive -Path $zip -DestinationPath $dest
        foreach ($cand in @($dest, (Join-Path $dest "ai-life-rescue"))) {
            if (Test-Path (Join-Path $cand "validate_windows.py")) { $found = $cand; break }
        }
        if ($found) {
            Write-Host "First run: double-click setup-and-run.bat in $found" -ForegroundColor Yellow
        }
    }
}
if (-not $found) {
    Write-Host "NOT FOUND. Download ai-life-rescue.zip, extract it fully, then" -ForegroundColor Red
    Write-Host "double-click RUN-VALIDATION.bat inside the extracted folder."
    pause; exit 1
}
Write-Host "Project folder: $found" -ForegroundColor Green
Set-Location $found
Write-Host "Windows: $([System.Environment]::OSVersion.VersionString)"
$launcher = Join-Path $found "RUN-VALIDATION.bat"
if (Test-Path $launcher) {
    & cmd /c "`"$launcher`""
} else {
    powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $found "validate-windows.ps1") -Quick
}
Write-Host "Done. Send validation-results.json from $found back for scoring."
pause
