param(
    [string]$DatasetName = "clean1004",
    [string]$MultiKDir = "Search BE/benchmark_artifacts/temp_multik_clean",
    [string]$FramesDir = "Unity CLI/VFXData/Frames",
    [int]$MaxEffects = 0,
    [string]$OnlyProfile = "",
    [string]$OnlyEmbedding = "",
    [switch]$SkipConvert
)

$ErrorActionPreference = "Stop"

$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Artifacts = Join-Path $Repo "Search BE\benchmark_artifacts"
$LogDir = Join-Path $Artifacts "prompt_k_sweep_logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$EnvPath = Join-Path $Repo "Search BE\.env"
if ((-not $env:GOOGLE_API_KEY) -and (Test-Path $EnvPath)) {
    foreach ($Line in Get-Content $EnvPath) {
        if ($Line -match '^\s*GOOGLE_API_KEY=(.+)\s*$') {
            $env:GOOGLE_API_KEY = $Matches[1].Trim()
        }
    }
}

$Weights = "0.7,0.3;0.5,0.5;0.3,0.7"
$Python = "python"

$Profiles = @(
    @{Slug="cloud_gemma4_31b"; Provider="google_ai_studio"; Model="gemma-4-31b-it"; Rate=15; Timeout=300},
    @{Slug="cloud_gemma4_26b"; Provider="google_ai_studio"; Model="gemma-4-26b-a4b-it"; Rate=15; Timeout=300},
    @{Slug="cloud_gemini35_flash"; Provider="google_ai_studio"; Model="gemini-3.5-flash"; Rate=15; Timeout=300},
    @{Slug="cloud_gemini31_pro"; Provider="google_ai_studio"; Model="gemini-3.1-pro-preview"; Rate=15; Timeout=300},
    @{Slug="local_gemma4_e4b"; Provider="ollama"; Model="gemma4:e4b"; Rate=0; Timeout=360}
)

if ($OnlyProfile) {
    $Profiles = @($Profiles | Where-Object { $_.Slug -eq $OnlyProfile })
    if (-not $Profiles) {
        throw "No profile matched -OnlyProfile '$OnlyProfile'"
    }
}

$Embeddings = @("normal", "qwen", "google001")
if ($OnlyEmbedding) {
    $Embeddings = @($Embeddings | Where-Object { $_ -eq $OnlyEmbedding })
    if (-not $Embeddings) {
        throw "No embedding mode matched -OnlyEmbedding '$OnlyEmbedding'"
    }
}

function Invoke-Logged {
    param(
        [string]$Label,
        [string[]]$CommandArgs
    )
    $LogPath = Join-Path $LogDir "$Label.log"
    $Stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $DisplayArgs = @()
    for ($i = 0; $i -lt $CommandArgs.Count; $i++) {
        if ($i -gt 0 -and $CommandArgs[$i - 1] -eq "--google-api-key") {
            $DisplayArgs += "<redacted>"
        } else {
            $DisplayArgs += $CommandArgs[$i]
        }
    }
    "[$Stamp] START $Label" | Tee-Object -FilePath $LogPath -Append
    "& $Python $($DisplayArgs -join ' ')" | Tee-Object -FilePath $LogPath -Append
    & $Python @CommandArgs 2>&1 | Tee-Object -FilePath $LogPath -Append
    if ($LASTEXITCODE -ne 0) {
        throw "Step failed: $Label. See $LogPath"
    }
    $Stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "[$Stamp] DONE $Label" | Tee-Object -FilePath $LogPath -Append
}

foreach ($Profile in $Profiles) {
    $Slug = "$DatasetName.$($Profile.Slug)"
    $Db = Join-Path $Artifacts "database.$Slug.generated.json"
    $PerEffect = Join-Path $Artifacts "database_per_effect_$Slug"
    $Sheets = Join-Path $Artifacts "contact_sheets_$Slug"
    $Cases = Join-Path $Artifacts "prompt_k_cases_$Slug.s3_k3.json"

    if ((-not $SkipConvert) -and (-not (Test-Path $Db))) {
        $ConvertArgs = @(
            "Search BE/convert_be.py",
            "--multik-dir", $MultiKDir,
            "--frames-dir", $FramesDir,
            "--output", $Db,
            "--output-per-effect-dir", $PerEffect,
            "--provider", $Profile.Provider,
            "--model", $Profile.Model,
            "--max-frames", "0",
            "--frame-input-mode", "contact-sheet",
            "--contact-sheet-dir", $Sheets,
            "--contact-sheet-layout", "view-timelines",
            "--contact-sheet-view-count", "8",
            "--contact-sheet-rows", "8",
            "--timeout-seconds", "$($Profile.Timeout)",
            "--max-retries", "2",
            "--rate-limit-per-minute", "$($Profile.Rate)",
            "--resume-existing"
        )
        if ($MaxEffects -gt 0) {
            $ConvertArgs += @("--max-effects", "$MaxEffects")
        }
        if ($Profile.Provider -eq "google_ai_studio" -and $env:GOOGLE_API_KEY) {
            $ConvertArgs += @("--google-api-key", $env:GOOGLE_API_KEY)
        }
        Invoke-Logged -Label "convert.$Slug" -CommandArgs $ConvertArgs
    }

    if (-not (Test-Path $Cases)) {
        Invoke-Logged -Label "cases.$Slug" -CommandArgs @(
            "Search BE/benchmark/build_prompt_k_cases.py",
            "--database-path", $Db,
            "--output", $Cases
        )
    }

    foreach ($Embedding in $Embeddings) {
        $OutBase = "benchmark_prompt_k_$Slug.$Embedding.s3_k3"
        $Raw = Join-Path $Artifacts "$OutBase.raw.json"
        $Report = Join-Path $Artifacts "$OutBase.report.md"
        $Options = Join-Path $Artifacts "k_menu_options_$Slug.$Embedding.json"
        if ((Test-Path $Raw) -and (Test-Path $Report)) {
            continue
        }

        $BenchArgs = @(
            "Search BE/benchmark/benchmark_k_menu.py",
            "--database-path", $Db,
            "--suite-mode", "full",
            "--query-source", "user-file",
            "--user-query-file", $Cases,
            "--menu-source", "user-file",
            "--fusion-weights", $Weights,
            "--output-report", $Report,
            "--output-raw", $Raw,
            "--output-menu-options", $Options
        )

        if ($Embedding -eq "qwen") {
            $QwenDb = Join-Path $Artifacts "database.$Slug.qwen3_embedding_4b.generated.json"
            $BenchArgs += @("--embedding-mode", "ollama-qwen3-4b", "--qwen-database-output", $QwenDb)
        } elseif ($Embedding -eq "google001") {
            $GoogleDb = Join-Path $Artifacts "database.$Slug.gemini_embedding_001.generated.json"
            $BenchArgs += @(
                "--embedding-mode", "google",
                "--google-embedding-model", "gemini-embedding-001",
                "--google-embedding-rate-limit-per-minute", "60",
                "--google-embedding-database-output", $GoogleDb
            )
        } else {
            $BenchArgs += @("--embedding-mode", "normal")
        }
        Invoke-Logged -Label "benchmark.$Slug.$Embedding" -CommandArgs $BenchArgs
    }
}

"Sweep finished at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Tee-Object -FilePath (Join-Path $LogDir "DONE.$DatasetName.txt") -Append
