param(
    [string]$UnityExe = "",
    [string]$PrefabFolder = "Assets/All VFX component",
    [string]$OutputRoot = "VFXData/PrefabScan",
    [int]$Limit = 0
)

$ErrorActionPreference = "Stop"

$ProjectPath = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $UnityExe) {
    $Candidates = @(
        "C:\Program Files\Unity\Hub\Editor\2022.3.62f3\Editor\Unity.exe",
        "C:\Program Files\Unity\Hub\Editor\2022.3.61f1\Editor\Unity.exe",
        "C:\Program Files\Unity\Hub\Editor\2022.3.60f1\Editor\Unity.exe"
    )
    foreach ($Candidate in $Candidates) {
        if (Test-Path $Candidate) {
            $UnityExe = $Candidate
            break
        }
    }
}

if (-not $UnityExe -or -not (Test-Path $UnityExe)) {
    throw "Unity.exe was not found. Pass -UnityExe 'C:\Path\To\Unity.exe'."
}

$env:VFX_SCAN_FOLDER = $PrefabFolder
$env:VFX_SCAN_OUTPUT = $OutputRoot
$env:VFX_SCAN_LIMIT = [string]$Limit

$LogPath = Join-Path $ProjectPath "VFXData\PrefabScan\unity_prefab_scan.log"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogPath) | Out-Null

& $UnityExe `
    -batchmode `
    -projectPath $ProjectPath `
    -executeMethod VFXPipeline.VFXPrefabScanner.ScanAllVfxPrefabs `
    -quit `
    -logFile $LogPath

Write-Host "Prefab scan complete. Reports are in: $ProjectPath\$OutputRoot"
