---
name: vfx-retrieval-benchmark
description: >-
  Run and audit automated S+K retrieval benchmarks, dataset cleanup checks, and
  leakage-controlled VLM evaluations for Niagara VFX libraries in SearchBE/benchmark/.
  Use when measuring Hit@1/MRR@5, auditing empty/corrupted captures, or testing weight sweeps.
---

# VFX Retrieval Benchmark & Audit

Use this skill when validating retrieval quality, auditing captured `NiagaraK` data, or comparing embedding/VLM models without identity leakage.

## Steps

1. **Audit Captured Data Quality**:
   ```powershell
   F:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe SearchBE\benchmark\analyze_vfxdata_cleanup.py `
     --multik-dir VFXData\NiagaraK `
     --frames-dir VFXData\Frames `
     --output-dir VFXData\CleanupAudit
   ```
   Verify zero empty/blank captures before building benchmark databases.

2. **Build Leakage-Controlled Stage 2 Database**:
   - When benchmarking true visual+kinematic retrieval (avoiding prefab/asset name memorization), ALWAYS pass `--exclude-name-hint` to `SearchBE\main.py convert`:
     ```powershell
     F:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe SearchBE\main.py convert --exclude-name-hint --frame-input-mode contact-sheet --max-frames 0
     ```

3. **Run Prompt x K-Menu Factorial Benchmark**:
   ```powershell
   F:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe SearchBE\main.py benchmark `
     --database-path VFXData\Database\database.niagara.json `
     --name niagara_v2 `
     --embeddings normal,qwen
   ```

4. **Inspect Reports**:
   - Check `SearchBE\benchmark_artifacts\benchmark_prompt_k_<name>.summary.md` for `Strict Hit@1`, `Hit@3`, `MRR@5` across `S-only`, `S70/K30`, `S50/K50`, `S30/K70`, and `K-only`.
   - Record query-construction rules, model versions, and image encoding (`JPG q85`) in experiment notes.
