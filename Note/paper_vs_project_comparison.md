# LaTeX Paper vs Project: Comparison and Fix Report

Generated: 2026-04-21
Scope: [Papers/LaTex Files/v001/v001.tex](../Papers/LaTex%20Files/v001/v001.tex) compared against `Search BE/`, `Unity CLI/Assets/Scripts/VFXPipeline/`, and benchmark artifacts under `Search BE/benchmark_artifacts/`.

---

## Summary

Seven factual discrepancies between the paper and the actual project were found. All seven have been corrected in `v001.tex`. The remaining sections (methodology narrative, figure references, formal definitions, future-work list) matched the project and were left unchanged.

| # | Location | Claim in Paper (before) | Actual (project source) | Status |
|---|----------|-------------------------|-------------------------|:------:|
| 1 | Table `tab:q10_summary` | Baseline duration 431.61 s, score 0.6791 | 414.64 s, 0.6927 | Fixed |
| 2 | Table `tab:q10_summary` | Extended duration 371.79 s, Strict@1 0.7000 | 402.07 s, 0.4000 | Fixed |
| 3 | Table `tab:q10_summary` | Noisy duration 392.25 s, Strict@1 0.7000 | 417.97 s, 0.6000 | Fixed |
| 4 | Table `tab:full22_main` | Hit@1 0.9545 at (1.0,0.0); avg score 0.6026 | 0.6818; 0.6499 | Fixed |
| 5 | Table `tab:top5_timing` + prose | Translation 2.1679 s (~2.17 s) | 45.9821 s (~46 s, Google AI Studio) | Fixed |
| 6 | Related Work §2.3 (KinemaFX) | "dual-distance metric with Z-score normalization" | No Z-score normalization in `engine.py`; fusion is a plain weighted sum | Fixed |
| 7 | Limitations §5.3 | Full22 kinematic-only Hit@1 = 0.1818 | 0.4545 | Fixed |

---

## 1. Query10 benchmark table

**Source of truth**: [Search BE/benchmark_artifacts/benchmark_query10_report.md](../Search%20BE/benchmark_artifacts/benchmark_query10_report.md) and [combined_query10_full22_top5_report.md](../Search%20BE/benchmark_artifacts/combined_query10_full22_top5_report.md).

The paper's Query10 summary table had inconsistent numbers across all three suites. The `Strict@1 at w_S=1` column on Extended-10 and Noisy-10 was notably inflated. Fixed values:

| Suite | Runs | Duration (s) | Best Avg Score | Best Relaxed@1 | Strict@1 at w_S=1 | Strict MRR@5 at w_S=1 |
|-------|-----:|-------------:|----------------|----------------|------------------:|-----------------------:|
| Baseline-10 | 500 | 414.64 | 0.6927 at (1.0, 0.0) | 1.0000 at (1.0, 0.0) | 0.9000 | 0.9500 |
| Extended-10 | 500 | 402.07 | 0.6662 at (1.0, 0.0) | 0.9000 at (0.7, 0.3) | 0.4000 | 0.5333 |
| Noisy-10 | 500 | 417.97 | 0.5746 at (1.0, 0.0) | 1.0000 at (0.7, 0.3) | 0.6000 | 0.7333 |

The prose at `\subsection{Query10 Benchmark}` was also updated so the narrative matches the new table: on Extended-10 the best relaxed Hit@1 sits at (0.7, 0.3), not (1.0, 0.0).

## 2. Full22 benchmark table

**Source of truth**: [benchmark_full22_report.md](../Search%20BE/benchmark_artifacts/benchmark_full22_report.md).

The paper previously reported Hit@1 = 0.9545 at (1.0, 0.0) and an average score curve that peaked at kinematic-only weighting (0.6069 at (0.0, 1.0)). Both were wrong. Correct row-by-row values, verified against 2200 runs:

| w_S | w_K | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed MRR@5 |
|----:|----:|----------:|---------:|---------:|---------:|-------------:|----------:|--------------:|
| 1.0 | 0.0 | 0.6499 | 0.3501 | 0.6818 | 0.7727 | 0.7311 | 0.6818 | 0.7311 |
| 0.7 | 0.3 | 0.6152 | 0.3848 | 0.6364 | 0.9091 | 0.7742 | 0.6364 | 0.7742 |
| 0.5 | 0.5 | 0.5950 | 0.4050 | 0.6818 | 0.9091 | 0.7955 | 0.6818 | 0.7955 |
| 0.3 | 0.7 | 0.5810 | 0.4190 | 0.6818 | 0.8636 | 0.7576 | 0.6818 | 0.7576 |
| 0.0 | 1.0 | 0.5724 | 0.4276 | 0.4545 | 0.6818 | 0.5530 | 0.4545 | 0.5530 |

The narrative in `\subsection{Full22 Benchmark}` now reflects the real pattern: best avg score and best Hit@1 at (1.0, 0.0); best MRR@5 at (0.5, 0.5); sharp drop at kinematic-only.

## 3. Top5 timing table and runtime prose

**Source of truth**: Weight Timing Summary section of [combined_query10_full22_top5_report.md](../Search%20BE/benchmark_artifacts/combined_query10_full22_top5_report.md).

The paper reported translation time as 2.1679 s; the actual average is 45.9821 s under the Google AI Studio `gemma-4-31b-it` provider. This is a ~20× underestimate and materially weakened the paper's latency discussion.

Fixed locations:
- `tab:top5_timing` row values (5 weight rows).
- §3.9 "Online query cost" paragraph now cites 45.98 s and explicitly notes provider-dependence (Ollama local vs Google AI Studio).
- §4.4 "Top5 Intent-Weight Study and Runtime" paragraph now cites 45.9821 s / 0.0075 s / 45.9896 s and notes retrieval is four orders of magnitude faster than translation.
- §5.2 "External LLM dependency" paragraph updated similarly.

The 99.98 % translation-share figure is preserved — it is correct either way (0.0075 / 45.9896 ≈ 0.0002).

## 4. Z-score normalization claim (Related Work §2.3)

**Source of truth**: [Search BE/engine.py](../Search%20BE/engine.py) — the scoring function computes `score = w_S * d_S + w_K * d_K` directly on raw distances, with only channel-availability renormalization. There is no Z-score, min-max, or any other distance-space normalization.

The claim that our method differs from KinemaFX by using "Z-score normalization" was therefore false. Reworded to the accurate differentiator: an exposed, user-controlled weighted fusion that keeps the semantic/kinematic balance an explicit parameter rather than an entangled learned score.

## 5. Full22 kinematic-only Hit@1 (Limitations §5.3)

The Limitations section cited Strict Hit@1 = 0.1818 as evidence that kinematic-only retrieval collapses when VFX Graph effects are unsampled. The correct value is 0.4545 (vs 0.6818 at semantic-only). The point still holds — kinematic-only is the worst configuration on Full22 — but the magnitude is smaller than previously stated.

---

## Items verified and kept as-is

- **Five fallback semantic descriptions**: confirmed 5 distinct effects (FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Orange_Slash_1, FX_Purple_Hit_02, FX_Weapon Effect) contain the fallback string `VFX <name> captured from gameplay-like frames.` in [database.converted.full.json](../Search%20BE/benchmark_artifacts/database.converted.full.json). The paper's "5 of 22 effects (22.7 %)" claim is correct.
- **N = 20 time steps, V = 8 viewpoints, 160 frames per effect**: matches [VFXCore.cs](../Unity%20CLI/Assets/Scripts/VFXPipeline/VFXCore.cs) `SamplingSettings.sampleCount = 8` (×2.5 default density → 20) and `CaptureSettings.viewCount = 8`.
- **Duration cap at 2 s**: `SamplingSettings.maxDuration = 2f` matches the Limitations description.
- **Hashed semantic embedding, dim = 1536**: `_hashed_embedding(text, dim=1536)` in [convert_be.py](../Search%20BE/convert_be.py) and [engine.py](../Search%20BE/engine.py). The paper's characterization as "deterministic SHA-256 hash projection" is accurate.
- **Kinematic formula weights** (0.20 / 0.45 / 0.35 and 0.5 / 0.3 / 0.2): match engine.py exactly.
- **Shape vocabulary = {circle, sphere, cylinder}**: matches `ClassifyShape()` in VFXCore.cs.
- **Color distance uses hue only**: matches engine.py line ~654 (`c_dist = np.mean(np.minimum(np.abs(h1 - h2), 1.0 - np.abs(h1 - h2)))`).
- **VFX Graph activated but not sampled**: matches `Vfxgraphcontroller.cs` (Play/Stop only) and VFXCore sampling that uses `GetComponentsInChildren<ParticleSystem>()`.
- **Mid-interval sampling `t_k = T/N · (k+0.5)`**: matches the sampling procedure in VFXCore.cs.
- **Frame cleaner with NO_FX reference image**: matches [frame_cleaner.py](../Search%20BE/frame_cleaner.py) exactly as described in §3.2 of the paper.
- **Two LLM providers (Ollama local, Google AI Studio)**: matches `translator.py`; default provider is `ollama`, but Top5 benchmark ran under `google_ai_studio / gemma-4-31b-it`, which is now stated explicitly alongside the 45.98 s figure.

---

## Remaining alignment risk

- The paper's abstract ("significantly improves retrieval accuracy compared to traditional tag-based or purely semantic search methods") is not directly supported by the current benchmarks, which show semantic-only as strongest at top-1. This is a framing claim rather than a numeric error, and was left for the author's judgment.
- The Future Work §5.4.2 statement that "a minimal implementation could extract per-frame bounding box, dominant color, and lifetime estimate from the VisualEffect API" describes intended work, not current code. Kept as stated.
- The statement that the top-1 adaptation prompt construction "is designed but not yet active in the command path" (§3.7) matches the current repo — adaptation scaffolding exists but no command wires it end-to-end.
