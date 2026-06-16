param(
    [string]$VisionModel = "gemma4:12b",
    [string]$EmbeddingModel = "qwen3-embedding:4b",
    [string]$OllamaUrl = "http://127.0.0.1:11434",
    [int]$VisionTimeoutSeconds = 1800,
    [int]$EmbeddingTimeoutSeconds = 1800,
    [int]$ProgressEvery = 25,
    [int]$PollSeconds = 60,
    [switch]$AutoStartOllama = $true,
    [string]$RunStamp = ""
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SearchBeDir = Split-Path -Parent $ScriptDir
$RepoRoot = Split-Path -Parent $SearchBeDir
Set-Location $RepoRoot

$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $Python = "python"
}

if ([string]::IsNullOrWhiteSpace($RunStamp)) {
    $RunStamp = Get-Date -Format "yyyyMMdd_HHmmss"
}
$BaseArtifactDir = "Search BE/benchmark_artifacts/png_vs_jpg_local"
$LogDir = Join-Path $BaseArtifactDir "logs_$RunStamp"
$ProgressPath = Join-Path $LogDir "png_vs_jpg_after_conversion_progress.json"
$ConversionProgressPath = "Unity CLI/VFXData/Frames_JPG_progress.json"
$MultiKDir = "Unity CLI/VFXData/MultiK"
$PngFramesDir = "Unity CLI/VFXData/Frames"
$JpgFramesDir = "Unity CLI/VFXData/Frames_JPG"
$PngRunDir = Join-Path $BaseArtifactDir "${RunStamp}_png"
$JpgRunDir = Join-Path $BaseArtifactDir "${RunStamp}_jpg"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Write-ProgressJson {
    param(
        [string]$Status,
        [string]$Phase,
        [string]$Message = "",
        [int]$ExitCode = -999
    )
    $payload = [ordered]@{
        status = $Status
        phase = $Phase
        message = $Message
        generated_at = (Get-Date).ToString("o")
        vision_model = $VisionModel
        embedding_model = $EmbeddingModel
        ollama_url = $OllamaUrl
        conversion_progress = (Resolve-Path $ConversionProgressPath -ErrorAction SilentlyContinue).Path
        png_run_dir = $PngRunDir
        jpg_run_dir = $JpgRunDir
        log_dir = $LogDir
    }
    if ($ExitCode -ne -999) {
        $payload.exit_code = $ExitCode
    }
    $payload | ConvertTo-Json -Depth 5 | Set-Content -Path $ProgressPath -Encoding UTF8
}

function Test-Ollama {
    try {
        $null = Invoke-RestMethod -Uri "$OllamaUrl/api/tags" -TimeoutSec 10
        return $true
    } catch {
        return $false
    }
}

function Try-StartOllama {
    if (-not $AutoStartOllama) {
        return
    }
    $ollamaCmd = Get-Command "ollama" -ErrorAction SilentlyContinue
    if ($ollamaCmd -eq $null) {
        return
    }
    $already = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "ollama.*serve" }
    if ($already) {
        return
    }
    Start-Process -FilePath $ollamaCmd.Source -ArgumentList @("serve") -WindowStyle Hidden | Out-Null
}

function Wait-ForJpgConversion {
    while ($true) {
        if (-not (Test-Path $ConversionProgressPath)) {
            Write-ProgressJson -Status "waiting" -Phase "wait_jpg_conversion" -Message "Waiting for Frames_JPG progress file."
            Start-Sleep -Seconds $PollSeconds
            continue
        }

        $progress = Get-Content $ConversionProgressPath -Raw | ConvertFrom-Json
        $isComplete = [string]$progress.status -eq "complete"
        $allDone = [int64]$progress.completed -ge [int64]$progress.total_png
        if ($isComplete -and $allDone) {
            Write-ProgressJson -Status "running" -Phase "jpg_conversion_complete" -Message "Frames_JPG conversion is complete."
            return
        }

        $message = "JPG conversion still running: $($progress.completed)/$($progress.total_png), ETA seconds=$($progress.eta_seconds)"
        Write-ProgressJson -Status "waiting" -Phase "wait_jpg_conversion" -Message $message
        Start-Sleep -Seconds $PollSeconds
    }
}

function Wait-ForOllama {
    while (-not (Test-Ollama)) {
        Write-ProgressJson -Status "waiting" -Phase "wait_ollama" -Message "Ollama is not reachable. Trying to start or waiting."
        Try-StartOllama
        Start-Sleep -Seconds $PollSeconds
    }
    Write-ProgressJson -Status "running" -Phase "ollama_ready" -Message "Ollama is reachable."
}

function Run-Benchmark {
    param(
        [string]$Label,
        [string]$FramesDir,
        [string]$RunDir
    )

    New-Item -ItemType Directory -Force -Path $RunDir | Out-Null
    $stdout = Join-Path $LogDir "${Label}.stdout.log"
    $stderr = Join-Path $LogDir "${Label}.stderr.log"

    Write-ProgressJson -Status "running" -Phase "benchmark_$Label" -Message "Starting $Label benchmark."

    $args = @(
        "Search BE/main.py",
        "benchmark",
        "--semantic-source", "local",
        "--name", "clean999_${Label}_local",
        "--run-dir", $RunDir,
        "--multik-dir", $MultiKDir,
        "--frames-dir", $FramesDir,
        "--vision-model", $VisionModel,
        "--vision-timeout-seconds", [string]$VisionTimeoutSeconds,
        "--embedding-timeout-seconds", [string]$EmbeddingTimeoutSeconds,
        "--ollama-url", $OllamaUrl,
        "--ollama-model", $EmbeddingModel,
        "--progress-every", [string]$ProgressEvery
    )

    Push-Location $RepoRoot
    try {
        & $Python @args > $stdout 2> $stderr
        $exitCode = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    if ($exitCode -ne 0) {
        Write-ProgressJson -Status "failed" -Phase "benchmark_$Label" -Message "$Label benchmark failed. Check $stderr." -ExitCode $exitCode
        throw "$Label benchmark failed with exit code $exitCode."
    }
    Write-ProgressJson -Status "running" -Phase "benchmark_${Label}_complete" -Message "$Label benchmark completed."
}

Write-ProgressJson -Status "running" -Phase "start" -Message "Waiting for JPG conversion, then running PNG and JPG local benchmarks."
Wait-ForJpgConversion
Wait-ForOllama
Run-Benchmark -Label "png" -FramesDir $PngFramesDir -RunDir $PngRunDir
Run-Benchmark -Label "jpg" -FramesDir $JpgFramesDir -RunDir $JpgRunDir
Write-ProgressJson -Status "complete" -Phase "complete" -Message "PNG and JPG local benchmarks completed."
