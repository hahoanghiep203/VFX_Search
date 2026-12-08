param(
    [string]$Configuration = "Development",
    [switch]$GenerateProjectFiles
)

$ErrorActionPreference = "Stop"

$UeRoot = "C:\Program Files\Epic Games\UE_5.8"
$BuildBat = Join-Path $UeRoot "Engine\Build\BatchFiles\Build.bat"
$DotNetExe = Join-Path $UeRoot "Engine\Binaries\ThirdParty\DotNet\10.0\win-x64\dotnet.exe"
$UbtDll = Join-Path $UeRoot "Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.dll"
$ProjectPath = "F:\Docs\VFX_Search_UE5\VFXSearchHost\VFXSearchHost.uproject"

if (-not (Test-Path $BuildBat)) {
    throw "UE 5.8 Build.bat not found at $BuildBat"
}

if ($GenerateProjectFiles) {
    Write-Host "[UE5.8] Generating Visual Studio project files..."
    $env:DOTNET_ROOT = Join-Path $UeRoot "Engine\Binaries\ThirdParty\DotNet\10.0\win-x64"
    & $DotNetExe $UbtDll -projectfiles -project="$ProjectPath" -game -rocket -progress
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

Write-Host "[UE5.8] Building VFXSearchHostEditor Win64 $Configuration..."
& $BuildBat VFXSearchHostEditor Win64 $Configuration -Project="$ProjectPath" -WaitMutex -FromMsBuild
exit $LASTEXITCODE
