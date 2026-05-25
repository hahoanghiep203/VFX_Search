# v001 Comparison - Local Gemma Full-Frame + Qwen3 Embedding

Reference: `Papers/LaTex Files/v001/v001.pdf`, Section 4.

## Setup

Current rerun:
- S generation: local Ollama `gemma4:e4b`
- S input: full capture folder per effect, 40 timesteps x 8 views = 320 frames
- Frame packaging: 8 view-timeline contact sheets per effect
- S embedding test: Ollama `qwen3-embedding:4b`
- Query K: local deterministic heuristic using the current K schema (`role`, HSVA `colorTrail`, `countCurve`, `weight`, tags)
- Dataset: 44 effects

Important difference from v001:
- v001 reports Full22 and Google/Gemma cloud descriptions.
- Current run uses 44 effects and smaller/local models, so equal or lower Query10 scores are acceptable if the weight trend is preserved.

## Full Benchmark Trend

v001 Full22:

| wS | wK | Avg Score | Strict@1 | Strict@3 | MRR@5 |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 0.6026 | 0.9545 | 0.9545 | 0.9659 |
| 0.7 | 0.3 | 0.5917 | 0.9091 | 0.9545 | 0.9318 |
| 0.5 | 0.5 | 0.5893 | 0.5909 | 0.8636 | 0.7455 |
| 0.3 | 0.7 | 0.5938 | 0.4545 | 0.7727 | 0.6023 |
| 0.0 | 1.0 | 0.6069 | 0.1818 | 0.5000 | 0.3561 |

Current Full44, repeated 20 times:

| wS | wK | Avg Score | Strict@1 | Strict@3 | MRR@5 |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 0.8796 | 0.9545 | 1.0000 | 0.9773 |
| 0.7 | 0.3 | 0.7928 | 0.8636 | 1.0000 | 0.9318 |
| 0.5 | 0.5 | 0.7432 | 0.5682 | 0.8182 | 0.6996 |
| 0.3 | 0.7 | 0.7032 | 0.3182 | 0.5909 | 0.4879 |
| 0.0 | 1.0 | 0.6585 | 0.0909 | 0.2045 | 0.1625 |

Interpretation:
- The main v001 pattern is preserved.
- Semantic-only is best for identity accuracy: `0.9545` Strict@1 in both v001 Full22 and current Full44.
- Accuracy degrades as K weight increases.
- K-only still produces relatively high average score but weak identity rank quality, matching the paper's score-vs-rank divergence claim.
- The lower K-only rank quality in the current run is plausible because the dataset is larger (44 vs 22) and query K is heuristic/local rather than LLM-translated.

## Query10 Trend

v001 Query10 summary:

| Suite | Runs | Best Avg Score | Best Relaxed@1 | Strict@1 at wS=1 |
|---|---:|---|---|---:|
| Baseline-10 | 500 | 0.6791 at (1.0, 0.0) | 1.0000 at (1.0, 0.0) | 0.9000 |
| Extended-10 | 500 | 0.6896 at (1.0, 0.0) | 0.9000 at (1.0, 0.0) | 0.7000 |
| Noisy-10 | 500 | 0.5754 at (1.0, 0.0) | 1.0000 at (0.7, 0.3) | 0.7000 |

Current Query10, repeated 10 times:

| Suite | Runs | Best Avg Score | Best Relaxed@1 | Strict@1 at wS=1 |
|---|---:|---|---|---:|
| Baseline-10 | 500 | 0.8603 at (1.0, 0.0) | 0.8000 at (1.0, 0.0) | 0.8000 |
| Extended-10 | 500 | 0.8739 at (1.0, 0.0) | 1.0000 at (1.0, 0.0) | 0.9000 |
| Noisy-10 | 500 | 0.8516 at (1.0, 0.0) | 0.8000 at (1.0, 0.0) | 0.6000 |

Interpretation:
- The semantic-heavy trend is preserved.
- Noisy-10 no longer shifts best Relaxed@1 to `(0.7, 0.3)`; this is expected because query K is now deterministic heuristic rather than cloud LLM-translated and the local S descriptions/embeddings differ from v001.
- The result still supports the intended claim: higher `wS` gives better target accuracy, while lower `wS` / higher `wK` changes retrieval toward kinematic similarity and away from identity accuracy.

## Artifacts

- Full repeated benchmark: `Search BE/benchmark_artifacts/benchmark_local_gemma_qwen3_4b_full44_repeats20_report.md`
- Query10 repeated benchmark: `Search BE/benchmark_artifacts/benchmark_local_gemma_qwen3_4b_query10_repeats10_report.md`
- Current S database: `Search BE/benchmark_artifacts/database.local_gemma_fullframes.generated.json`
- Current Qwen database: `Search BE/benchmark_artifacts/database.local_gemma_qwen3_embedding_4b.generated.json`

