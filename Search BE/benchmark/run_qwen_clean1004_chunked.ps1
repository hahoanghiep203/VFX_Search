$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = "D:\Programs\Python\Python314\python.exe"
$artifactDir = Join-Path $repoRoot "Search BE\benchmark_artifacts"

& $python `
  (Join-Path $repoRoot "Search BE\benchmark\benchmark_k_menu.py") `
  --database-path (Join-Path $artifactDir "database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json") `
  --suite-mode full `
  --query-source user-file `
  --user-query-file (Join-Path $artifactDir "prompt_k_cases_clean1004.cloud_gemma4_31b.s3_k3.json") `
  --menu-source user-file `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --output-report (Join-Path $artifactDir "benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.report.md") `
  --output-raw (Join-Path $artifactDir "benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json") `
  --output-menu-options (Join-Path $artifactDir "k_menu_options_clean1004.cloud_gemma4_31b.qwen.json") `
  --embedding-mode ollama-qwen3-4b `
  --progress-every 10
