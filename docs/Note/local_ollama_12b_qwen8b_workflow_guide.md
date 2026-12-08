# Local Ollama 12B + Qwen 8B Workflow Guide

Detailed run guide:

```text
Search BE/benchmark/RUN_LOCAL_OLLAMA_12B_QWEN8B.md
```

Short version:

1. Run from repo root.
2. Open/start Ollama.
3. Confirm models:

```powershell
ollama show gemma4:12b
ollama show qwen3-embedding:8b
```

4. Always pass the embedding model explicitly:

```powershell
--ollama-model "qwen3-embedding:8b"
```

5. Main inputs:

```text
Unity CLI/VFXData/MultiK
Unity CLI/VFXData/Frames
```

6. Recommended artifacts folder:

```text
Search BE/benchmark_artifacts/local_ollama_12b_qwen8b
```

7. Full benchmark command is documented in:

```text
Search BE/benchmark/RUN_LOCAL_OLLAMA_12B_QWEN8B.md
```

8. Resume by reusing the same run folder with `--run-dir`.

9. Do not use `--force-database`, `--reembed-qwen`, or `--force-benchmark` unless intentionally restarting that stage.

