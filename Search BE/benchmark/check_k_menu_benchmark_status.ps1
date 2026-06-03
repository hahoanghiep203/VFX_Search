param(
    [string]$ArtifactDir = "Search BE/benchmark_artifacts",
    [string]$NameFilter = "benchmark_k_menu_full*"
)

$ErrorActionPreference = "SilentlyContinue"

Write-Host "== Python benchmark processes =="
$processes = Get-CimInstance Win32_Process |
    Where-Object {
        $_.Name -like "python*" -and
        ($_.CommandLine -like "*benchmark_k_menu.py*" -or $_.CommandLine -like "*Search BE/benchmark_k_menu*")
    }

if (-not $processes) {
    Write-Host "No benchmark_k_menu.py Python process found."
} else {
    foreach ($proc in $processes) {
        $start = [Management.ManagementDateTimeConverter]::ToDateTime($proc.CreationDate)
        $runtime = (Get-Date) - $start
        Write-Host ("PID: {0}" -f $proc.ProcessId)
        Write-Host ("Started: {0}" -f $start)
        Write-Host ("Runtime: {0:dd\.hh\:mm\:ss}" -f $runtime)
        Write-Host ("Command: {0}" -f $proc.CommandLine)
        Write-Host ""
    }
}

Write-Host "== Expected output files =="
$artifactPath = Resolve-Path $ArtifactDir
if (-not $artifactPath) {
    Write-Host "Artifact directory not found: $ArtifactDir"
    exit 0
}

$files = Get-ChildItem -Path $artifactPath -Filter $NameFilter |
    Sort-Object LastWriteTime -Descending |
    Select-Object Name, Length, LastWriteTime

if (-not $files) {
    Write-Host "No matching output files yet: $ArtifactDir/$NameFilter"
    Write-Host "This benchmark writes final raw/report files at the end of the run."
} else {
    $files | Format-Table -AutoSize
}

Write-Host ""
Write-Host "If a raw JSON exists, quick summary:"
$rawFiles = Get-ChildItem -Path $artifactPath -Filter "$NameFilter.json" |
    Sort-Object LastWriteTime -Descending

foreach ($raw in $rawFiles) {
    try {
        $json = Get-Content -Path $raw.FullName -Raw | ConvertFrom-Json
        Write-Host ("{0}: effects={1}, suite_mode={2}, menu_source={3}" -f $raw.Name, $json.effect_count, $json.suite_mode, $json.menu_source)
    } catch {
        Write-Host ("{0}: exists but is not readable JSON yet" -f $raw.Name)
    }
}
