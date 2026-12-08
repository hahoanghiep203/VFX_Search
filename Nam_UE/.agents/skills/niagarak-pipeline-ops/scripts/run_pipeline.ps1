param(
    [ValidateSet("test", "capture", "convert", "serve", "all")]
    [string]$Step = "test",
    [string]$ContentPath = "/Game/VFX",
    [string]$Provider = "auto",
    [switch]$ForceCapture
)

$ErrorActionPreference = "Stop"

$Root = "F:\Docs\VFX_Search_UE5"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$UeCmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$UProject = Join-Path $Root "VFXSearchHost\VFXSearchHost.uproject"

if (-not (Test-Path $Python)) {
    throw "Python venv not found at $Python"
}

if ($Step -in @("test", "all")) {
    Write-Host "[Pipeline] Running unit tests..."
    & $Python -m unittest discover -s (Join-Path $Root "SearchBE\tests") -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($Step -in @("capture", "all")) {
    Write-Host "[Pipeline] Running UE 5.8.4 VFXCapture commandlet on $ContentPath..."
    $forceFlag = if ($ForceCapture) { "-Force" } else { "" }
    & $UeCmd $UProject -run=VFXCapture "-Path=$ContentPath" $forceFlag -unattended -nop4 -nosplash
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($Step -in @("convert", "all")) {
    Write-Host "[Pipeline] Converting NiagaraK -> database.niagara.json..."
    & $Python (Join-Path $Root "SearchBE\main.py") convert `
        --multik-dir (Join-Path $Root "VFXData\NiagaraK") `
        --frames-dir (Join-Path $Root "VFXData\Frames") `
        --output (Join-Path $Root "VFXData\Database\database.niagara.json") `
        --output-per-effect-dir (Join-Path $Root "VFXData\Database\PerEffect") `
        --provider $Provider `
        --frame-input-mode contact-sheet `
        --max-frames 0 `
        --resume-existing
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($Step -eq "serve") {
    Write-Host "[Pipeline] Starting SearchBE HTTP server on port 8008..."
    & $Python (Join-Path $Root "SearchBE\main.py") serve --host 127.0.0.1 --port 8008
}
