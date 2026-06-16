$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$unityProject = Join-Path $repoRoot "Unity CLI"

Write-Host "Checking Unity project pull..." -ForegroundColor Cyan
Write-Host "Unity project folder: $unityProject"

$required = @(
    "Assets",
    "Packages/manifest.json",
    "Packages/packages-lock.json",
    "ProjectSettings/ProjectVersion.txt",
    "ProjectSettings/ProjectSettings.asset"
)

$missing = @()
foreach ($rel in $required) {
    $path = Join-Path $unityProject $rel
    if (-not (Test-Path $path)) {
        $missing += $rel
    }
}

if ($missing.Count -gt 0) {
    Write-Host ""
    Write-Host "Missing required Unity project files:" -ForegroundColor Red
    $missing | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    Write-Host ""
    Write-Host "This folder will not open correctly in Unity Hub until those files exist."
    exit 1
}

$projectVersionPath = Join-Path $unityProject "ProjectSettings/ProjectVersion.txt"
$projectVersion = Get-Content -Raw $projectVersionPath
Write-Host ""
Write-Host "ProjectVersion.txt:" -ForegroundColor Green
Write-Host $projectVersion.Trim()

$manifestPath = Join-Path $unityProject "Packages/manifest.json"
$manifest = Get-Content -Raw $manifestPath
if ($manifest -match '"file:com\.ivanmurzak\.unity\.mcp"' -and -not (Test-Path (Join-Path $unityProject "Packages/com.ivanmurzak.unity.mcp"))) {
    Write-Host "Missing embedded package: Packages/com.ivanmurzak.unity.mcp" -ForegroundColor Red
    exit 1
}
if ($manifest -match '"file:extensions\.unity\.playerprefsex"' -and -not (Test-Path (Join-Path $unityProject "Packages/extensions.unity.playerprefsex"))) {
    Write-Host "Missing embedded package: Packages/extensions.unity.playerprefsex" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Checking for unresolved Git LFS pointer files in tracked Unity files..." -ForegroundColor Cyan
$trackedUnityFiles = git -C $repoRoot ls-files "Unity CLI" |
    Where-Object { $_ -match '\.(png|jpg|jpeg|prefab|fbx|vfx|pdf)$' }

$lfsPointers = @()
foreach ($relPath in $trackedUnityFiles) {
    $path = Join-Path $repoRoot $relPath
    if (-not (Test-Path -LiteralPath $path)) {
        continue
    }
    $item = Get-Item -LiteralPath $path
    if ($item.Length -ge 300) {
        continue
    }
    try {
        $firstLine = Get-Content -LiteralPath $path -TotalCount 1 -ErrorAction Stop
        if ($firstLine -like "version https://git-lfs.github.com/spec/v1*") {
            $lfsPointers += $item
            if ($lfsPointers.Count -ge 20) {
                break
            }
        }
    } catch {
    }
}

if ($lfsPointers) {
    Write-Host ""
    Write-Host "Found unresolved Git LFS pointer files. Run these from repo root:" -ForegroundColor Yellow
    Write-Host "  git lfs install"
    Write-Host "  git lfs pull"
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Yellow
    $lfsPointers | ForEach-Object { Write-Host "  - $($_.FullName.Substring($repoRoot.Length + 1))" }
    exit 2
}

Write-Host ""
Write-Host "Unity project pull looks usable." -ForegroundColor Green
Write-Host "Open this exact folder in Unity Hub:" -ForegroundColor Green
Write-Host "  $unityProject"
