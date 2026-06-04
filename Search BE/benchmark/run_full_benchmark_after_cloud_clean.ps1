param(
  [int]$CleanupProcessId = 0,
  [int]$TargetCount = 1000,
  [int]$PollSeconds = 300,
  [string]$RunName = "clean1000.cloud_gemma4_31b_vlm",
  [string]$CloudModel = "gemma-4-31b-it",
  [string]$Embeddings = "normal,qwen",
  [double]$CloudRateLimitPerMinute = 15,
  [int]$VisionTimeoutSeconds = 900,
  [int]$EmbeddingTimeoutSeconds = 1800
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }
$artifactDir = Join-Path $repoRoot "Search BE\benchmark_artifacts"
$cleanDir = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000"
$manifestPath = Join-Path $artifactDir "temp_multik_cloud31b_consensus1000_manifest.json"
$logDir = Join-Path $artifactDir "cloud31b_full_benchmark_logs"
$logPath = Join-Path $logDir "watch_and_benchmark.log"

New-Item -ItemType Directory -Force -Path $logDir | Out-Null
Set-Location $repoRoot

function Write-Log {
  param([string]$Message)
  $line = "[$((Get-Date).ToString("o"))] $Message"
  $line | Tee-Object -FilePath $logPath -Append
}

function Test-CleanupRunning {
  if ($CleanupProcessId -gt 0 -and (Get-Process -Id $CleanupProcessId -ErrorAction SilentlyContinue)) {
    return $true
  }
  $running = Get-CimInstance Win32_Process |
    Where-Object { $_.CommandLine -match "run_cloud31b_vlm_consensus_clean|analyze_vfx_vlm_quality|analyze_vfx_images" -and $_.ProcessId -ne $PID }
  return [bool]$running
}

function Get-SelectedCount {
  if (!(Test-Path -LiteralPath $manifestPath)) {
    return 0
  }
  try {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    return [int]$manifest.selected_count
  } catch {
    return 0
  }
}

Write-Log "Waiting for cloud clean consensus manifest: $manifestPath"
while ($true) {
  $selected = Get-SelectedCount
  if ($selected -ge $TargetCount -and (Test-Path -LiteralPath $cleanDir)) {
    Write-Log "Consensus clean dataset ready with selected_count=$selected"
    break
  }

  $cleanupRunning = Test-CleanupRunning
  Write-Log "Waiting: selected_count=$selected target=$TargetCount cleanup_running=$cleanupRunning"
  if (!$cleanupRunning -and $selected -lt $TargetCount) {
    throw "Cleanup is not running and consensus manifest is not ready. selected_count=$selected target=$TargetCount"
  }
  Start-Sleep -Seconds $PollSeconds
}

$args = @(
  "Search BE/main.py",
  "benchmark",
  "--semantic-source", "cloud",
  "--cloud-vision-model", $CloudModel,
  "--multik-dir", "Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000",
  "--frames-dir", "Unity CLI/VFXData/Frames",
  "--name", $RunName,
  "--embeddings", $Embeddings,
  "--vision-max-frames", "0",
  "--vision-timeout-seconds", "$VisionTimeoutSeconds",
  "--embedding-timeout-seconds", "$EmbeddingTimeoutSeconds",
  "--cloud-rate-limit-per-minute", "$CloudRateLimitPerMinute",
  "--progress-every", "10"
)

Write-Log "Starting full benchmark pipeline: $python $($args -join ' ')"
$started = Get-Date
& $python @args 2>&1 | Tee-Object -FilePath $logPath -Append
$code = $LASTEXITCODE
$finished = Get-Date
Write-Log "Benchmark pipeline exited code=$code elapsed_seconds=$([math]::Round(($finished - $started).TotalSeconds, 2))"
if ($code -ne 0) {
  throw "Benchmark pipeline failed with exit code $code. See $logPath"
}
