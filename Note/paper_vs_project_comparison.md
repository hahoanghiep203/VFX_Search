# LaTeX Paper vs Project: Comparison and Fix Report

Generated: 2026-04-21
Scope: [Papers/LaTex Files/v001/v001.tex](../Papers/LaTex%20Files/v001/v001.tex) compared against `Search BE/`, `Unity CLI/Assets/Scripts/VFXPipeline/`.

**Benchmark source of truth**: [Note/test1_combined_query10_full22_top5_report (1).md](test1_combined_query10_full22_top5_report%20(1).md). The paper's Query10, Full22, and Top5 tables are keyed to this snapshot (the `test1` run). The newer `Search BE/benchmark_artifacts/` outputs (produced after a re-run with different provider behavior) are retained in-repo for reference but are **not** the figures cited in the paper.

---

## Summary

The paper's benchmark tables and prose are keyed to the `test1` snapshot (see [test1_combined_query10_full22_top5_report (1).md](test1_combined_query10_full22_top5_report%20(1).md)). Two classes of issues were audited against the project:

1. **Numeric entries in the three benchmark tables** — verified row-by-row against the `test1` source. All table rows and prose figures in the paper now match `test1` exactly (see detailed sections below).
2. **Code-level claims in Related Work and Methodology** — one false claim was corrected independently of the benchmark source.

| # | Location | Claim in Paper (before) | Resolution | Status |
|---|----------|-------------------------|------------|:------:|
| 1 | Related Work §2.3 (KinemaFX) | "dual-distance metric with Z-score normalization" | Not implemented in `engine.py` (raw weighted sum of $d_S$ and $d_K$). Reworded to an accurate differentiator: exposed, user-controlled weighted fusion. Z-score normalization is now listed in Future Work §5.4.3 as a planned calibration step. | Fixed |
| 2 | Query10, Full22, Top5 tables and timing prose | Mixed source of truth during earlier editing | All rows verified against `test1`: Baseline 431.61 s / 0.6791, Extended 371.79 s / 0.6896, Noisy 392.25 s / 0.5754; Full22 Hit@1 0.9545 at (1.0,0.0); Top5 translation 2.1679 s, search 0.0085 s, total 2.1763 s | Fixed |

---

## 1. Query10 benchmark table

**Source of truth**: [test1_combined_query10_full22_top5_report (1).md](test1_combined_query10_full22_top5_report%20(1).md), Query10 section.

| Suite | Runs | Duration (s) | Best Avg Score | Best Relaxed@1 | Strict@1 at w_S=1 | Strict MRR@5 at w_S=1 |
|-------|-----:|-------------:|----------------|----------------|------------------:|-----------------------:|
| Baseline-10 | 500 | 431.61 | 0.6791 at (1.0, 0.0) | 1.0000 at (1.0, 0.0) | 0.9000 | 0.9500 |
| Extended-10 | 500 | 371.79 | 0.6896 at (1.0, 0.0) | 0.9000 at (1.0, 0.0) | 0.7000 | 0.7700 |
| Noisy-10 | 500 | 392.25 | 0.5754 at (1.0, 0.0) | 1.0000 at (0.7, 0.3) | 0.7000 | 0.7833 |

The narrative at `\subsection{Query10 Benchmark}` reads: Baseline-10 and Extended-10 are won by semantic-only on both Avg Score and Relaxed Hit@1; Noisy-10 shifts Relaxed Hit@1 to (0.7, 0.3) — a robustness signal for mixed weighting under typo-noisy phrasing.

## 2. Full22 benchmark table

**Source of truth**: `test1` report, Full22 section (2200 runs).

| w_S | w_K | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed MRR@5 |
|----:|----:|----------:|---------:|---------:|---------:|-------------:|----------:|--------------:|
| 1.0 | 0.0 | 0.6026 | 0.3974 | 0.9545 | 0.9545 | 0.9659 | 0.9545 | 0.9659 |
| 0.7 | 0.3 | 0.5917 | 0.4083 | 0.9091 | 0.9545 | 0.9318 | 0.9091 | 0.9318 |
| 0.5 | 0.5 | 0.5893 | 0.4107 | 0.5909 | 0.8636 | 0.7455 | 0.5909 | 0.7455 |
| 0.3 | 0.7 | 0.5938 | 0.4062 | 0.4545 | 0.7727 | 0.6023 | 0.4545 | 0.6023 |
| 0.0 | 1.0 | 0.6069 | 0.3931 | 0.1818 | 0.5000 | 0.3561 | 0.1818 | 0.3561 |

Narrative in `\subsection{Full22 Benchmark}`: highest avg score at kinematic-only (0.6069 at (0.0, 1.0)); best Strict/Relaxed Hit@1 at semantic-only (0.9545 at (1.0, 0.0)); rank quality degrades as $w_K$ rises. This score-vs-rank divergence is the pattern cited against prior fusion-choice literature.

## 3. Top5 timing table and runtime prose

**Source of truth**: `test1` report, Weight Timing Summary (Google AI Studio / gemma-4-31b-it).

| w_S | w_K | Avg Translate (s) | Avg Search (s) | Avg Total (s) |
|----:|----:|------------------:|---------------:|--------------:|
| 1.0 | 0.0 | 2.1679 | 0.0091 | 2.1770 |
| 0.7 | 0.3 | 2.1679 | 0.0081 | 2.1760 |
| 0.5 | 0.5 | 2.1679 | 0.0083 | 2.1762 |
| 0.3 | 0.7 | 2.1679 | 0.0086 | 2.1764 |
| 0.0 | 1.0 | 2.1679 | 0.0083 | 2.1761 |

Prose locations citing this table:
- §3.9 "Online query cost" — 2.17 s translation average under the Google AI Studio path; Ollama path is host-dependent.
- §4.4 "Top5 Intent-Weight Study and Runtime" — 2.1679 s / 0.0085 s / 2.1763 s; retrieval is more than two orders of magnitude faster than translation.
- §5.2 "External LLM dependency" and §5.3 "Implications for Interpreting Results" — consistent with 99.6 % translation share (0.0085 / 2.1763 ≈ 0.004).

## 4. Z-score normalization claim (Related Work §2.3)

**Source of truth**: [Search BE/engine.py](../Search%20BE/engine.py) — the scoring function computes `score = w_S * d_S + w_K * d_K` directly on raw distances, with only channel-availability renormalization. There is no Z-score, min-max, or any other distance-space normalization.

The claim that our method differs from KinemaFX by using "Z-score normalization" was therefore false as a description of the current implementation. Two changes made:
1. Related Work §2.3 reworded to an accurate differentiator — an exposed, user-controlled weighted fusion keeps the semantic/kinematic balance an explicit parameter rather than an entangled learned score.
2. Z-score distance normalization added to Future Work as §5.4.3, positioned after the two channel upgrades (real embeddings + richer kinematic capture) since its utility only materializes once the two channel distributions are stable.

---

## Items verified and kept as-is

- **Five fallback semantic descriptions**: confirmed 5 distinct effects (FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Orange_Slash_1, FX_Purple_Hit_02, FX_Weapon Effect) contain the fallback string `VFX <name> captured from gameplay-like frames.` in the converted database. The paper's "5 of 22 effects (22.7 %)" claim is correct.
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
