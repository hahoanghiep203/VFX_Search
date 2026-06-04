param(
  [int]$Runs = 3,
  [int]$TargetCount = 1000,
  [string]$Model = "gemma-4-31b-it",
  [double]$RateLimitPerMinute = 15,
  [int]$TimeoutSeconds = 900,
  [int]$MaxRetries = 4,
  [double]$RetryBackoffSeconds = 60,
  [int]$ProgressEvery = 5,
  [int]$MaxEffects = 0
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }
$vfxData = Join-Path $repoRoot "Unity CLI\VFXData"
$multik = Join-Path $vfxData "MultiK"
$frames = Join-Path $vfxData "Frames"
$auditRoot = Join-Path $vfxData "CleanupAudit"
$artifactDir = Join-Path $repoRoot "Search BE\benchmark_artifacts"
$logDir = Join-Path $artifactDir "cloud31b_vlm_clean_logs"
$consensusOutput = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000"
$consensusManifest = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000_manifest.json"
$consensusCsv = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000_ranking.csv"
$consensusReport = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000_report.md"

New-Item -ItemType Directory -Force -Path $auditRoot, $artifactDir, $logDir | Out-Null
Set-Location $repoRoot

function Invoke-Step {
  param(
    [string]$Name,
    [string[]]$StepArgs,
    [string]$LogPath
  )
  $started = Get-Date
  "[$($started.ToString("o"))] START $Name" | Tee-Object -FilePath $LogPath -Append
  & $python @StepArgs 2>&1 | Tee-Object -FilePath $LogPath -Append
  $code = $LASTEXITCODE
  $finished = Get-Date
  "[$($finished.ToString("o"))] END $Name exit=$code elapsed_seconds=$([math]::Round(($finished - $started).TotalSeconds, 2))" | Tee-Object -FilePath $LogPath -Append
  if ($code -ne 0) {
    throw "$Name failed with exit code $code. See $LogPath"
  }
}

for ($run = 1; $run -le $Runs; $run++) {
  $runName = "cloud_gemma4_31b_run$run"
  $out = Join-Path $auditRoot $runName
  $log = Join-Path $logDir "$runName.log"
  New-Item -ItemType Directory -Force -Path $out | Out-Null

  Invoke-Step "data audit $runName" @(
    "Search BE/benchmark/analyze_vfxdata_cleanup.py",
    "--vfxdata", "Unity CLI/VFXData",
    "--output", "Unity CLI/VFXData/CleanupAudit/$runName"
  ) $log

  Invoke-Step "image audit $runName" @(
    "Search BE/benchmark/analyze_vfx_images.py",
    "--vfxdata", "Unity CLI/VFXData",
    "--output", "Unity CLI/VFXData/CleanupAudit/$runName",
    "--view", "2",
    "--expected-frames", "40",
    "--expected-views", "8",
    "--decode-content"
  ) $log

  $vlmArgs = @(
    "Search BE/benchmark/analyze_vfx_vlm_quality.py",
    "--provider", "google_ai_studio",
    "--model", $Model,
    "--multik", "Unity CLI/VFXData/MultiK",
    "--frames-dir", "Unity CLI/VFXData/Frames",
    "--output", "Unity CLI/VFXData/CleanupAudit/$runName",
    "--timeout-seconds", "$TimeoutSeconds",
    "--max-retries", "$MaxRetries",
    "--retry-backoff-seconds", "$RetryBackoffSeconds",
    "--rate-limit-per-minute", "$RateLimitPerMinute",
    "--resume",
    "--fail-fast",
    "--progress-every", "$ProgressEvery"
  )
  if ($MaxEffects -gt 0) {
    $vlmArgs += @("--max-effects", "$MaxEffects")
  }
  Invoke-Step "cloud VLM quality audit $runName" $vlmArgs $log
}

Invoke-Step "consensus clean best $TargetCount" @(
  "Search BE/benchmark/build_consensus_clean_multik.py",
  "--multik", "Unity CLI/VFXData/MultiK",
  "--audit-glob", "Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run*",
  "--target-count", "$TargetCount",
  "--output", "Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000",
  "--manifest", "Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000_manifest.json",
  "--csv", "Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000_ranking.csv",
  "--report", "Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000_report.md"
) (Join-Path $logDir "consensus.log")

Write-Host "Consensus clean folder: $consensusOutput"
Write-Host "Manifest: $consensusManifest"
Write-Host "Ranking CSV: $consensusCsv"
Write-Host "Report: $consensusReport"
