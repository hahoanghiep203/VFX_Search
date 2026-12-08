# Unity VFX model comparison

The benchmark used 12 existing Unity effects and ran image captioning locally on the RTX 5060 Ti.
Each model received the same unlabeled 512 × 512 contact sheet per effect. The four images use camera view 1.
Each panel is the frame with the highest temporal pixel contrast in its quarter of the capture.

[Sample overview](../Unity%20CLI/VFXData/VLMBenchmark/overview.jpg) · [Input manifest](../Unity%20CLI/VFXData/VLMBenchmark/input/manifest.json) · [Full results](../Unity%20CLI/VFXData/VLMBenchmark/summary.json) · [Benchmark runner](../Unity%20CLI/VFXData/VLMBenchmark/benchmark.py) · [HTTP validation](../Unity%20CLI/VFXData/VLMBenchmark/http-smoke.json)

## Visual-query retrieval

| Model | Caption-only top 1 / top 3 | Caption-only MRR | Pipeline hybrid top 1 / top 3 | Median caption | Total GPU peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Qwen3.8 27B UD-Q3_K_XL](../Unity%20CLI/VFXData/VLMBenchmark/qwen38.json) | 10/12 · 11/12 | 0.887 | 10/12 · 11/12 | 2.68 s | 14,553 MiB |
| [Qwen3.6 35B-A3B UD-Q3_K_M](../Unity%20CLI/VFXData/VLMBenchmark/qwen36.json) | 9/12 · 12/12 | 0.847 | 10/12 · 12/12 | 1.83 s | 15,209 MiB |
| [Qwen3.5 9B Q4_K_M](../Unity%20CLI/VFXData/VLMBenchmark/qwen35.json) | 9/12 · 11/12 | 0.840 | 9/12 · 11/12 | 1.23 s | 7,634 MiB |
| [MiniCPM-V 4.7 35B-A3B IQ3_M](../Unity%20CLI/VFXData/VLMBenchmark/minicpm47.json) | 9/12 · 9/12 | 0.812 | 9/12 · 12/12 | 4.69 s | 14,563 MiB |
| [Gemma 4 12B Q4_K_M](../Unity%20CLI/VFXData/VLMBenchmark/gemma12.json) | 8/12 · 10/12 | 0.774 | 9/12 · 12/12 | 1.23 s | 9,200 MiB |
| [Gemma 4 26B-A4B UD-Q3_K_M](../Unity%20CLI/VFXData/VLMBenchmark/gemma26.json) | 8/12 · 10/12 | 0.769 | 10/12 · 10/12 | 0.67 s | 15,217 MiB |
| [LFM3-Omni 2B Q4_K_M](../Unity%20CLI/VFXData/VLMBenchmark/lfm3.json) | 8/12 · 10/12 | 0.767 | 8/12 · 10/12 | 0.49 s | 3,413 MiB |
| [MiniCPM-o 4.5 Q4_K_M](../Unity%20CLI/VFXData/VLMBenchmark/minicpmo.json) | 7/12 · 10/12 | 0.715 | 8/12 · 12/12 | 0.81 s | 7,931 MiB |

## Reference runs

| Reference | Production lexical top 1 / top 3 | Pipeline hybrid top 1 / top 3 |
| --- | ---: | ---: |
| Prefab names only | 2/12 · 9/12 | 5/12 · 11/12 |
| Existing database descriptions | 11/12 · 12/12 | 10/12 · 12/12 |

Caption-only scores use the production BM25 scorer with the visible captions as its only text.
Pipeline hybrid scores use the production MultiK-to-Stage-2 converter and ranking engine at 30% lexical and 70% kinematic weight.
The production path includes prefab names. The existing database descriptions are a historical baseline with their original text and names.
The report JSON also includes a separate suite of asset-lookup queries and per-query rankings.

GPU peak is the sampled whole-device allocation, including desktop usage. Caption time is the median across the 12 requests.
Models ran one at a time with 4,096 context tokens using llama.cpp b12521 with Vulkan. The runner caps generation at 112 tokens.
Results apply to this small captured-image set. Dense embeddings, native video input, audio, and co-resident model performance remain unmeasured.
