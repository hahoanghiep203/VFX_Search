# Publish a completed capture once Unreal has written the final manifest.
param(
    [Parameter(Mandatory)] [string] $Manifest,
    [Parameter(Mandatory)] [string] $OutputDirectory,
    [Parameter(Mandatory)] [string] $Python,
    [Parameter(Mandatory)] [int] $EditorPid
)
$ErrorActionPreference = 'Stop'
$deadline = (Get-Date).AddHours(1)
while (!(Test-Path -LiteralPath $Manifest)) {
    if (!(Get-Process -Id $EditorPid -ErrorAction SilentlyContinue) -or (Get-Date) -ge $deadline) {
        throw 'Unreal exited before writing the manifest, or capture timed out.'
    }
    Start-Sleep -Seconds 5
}
Start-Sleep -Seconds 2
& $Python (Join-Path $PSScriptRoot 'build_ue_view_review.py') $Manifest $OutputDirectory --feature NS_ActiveAtom NS_EyeColor NS_Explosion NS_Worm-Hole
exit $LASTEXITCODE
