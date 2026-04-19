# Search BE Benchmark Plus

## Recommended Benchmark
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Stability: repeat with fixed config and inspect std
- Robustness: add typo/noisy query suite to test resilience
- Cost/runtime: total run time and translation call count

## Full-22-VFX-By-ID Suite
- Queries: 22
- Repeats: 20
- Total runs: 2200
- Duration: 866.75s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6499
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.6818

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 440 | 0.6499 | 0.3501 | 0.6818 | 0.7727 | 0.7311 | 0.6818 | 0.7727 | 0.7311 |
| 0.7 | 0.3 | 440 | 0.6152 | 0.3848 | 0.6364 | 0.9091 | 0.7742 | 0.6364 | 0.9091 | 0.7742 |
| 0.5 | 0.5 | 440 | 0.5950 | 0.4050 | 0.6818 | 0.9091 | 0.7955 | 0.6818 | 0.9091 | 0.7955 |
| 0.3 | 0.7 | 440 | 0.5810 | 0.4190 | 0.6818 | 0.8636 | 0.7576 | 0.6818 | 0.8636 | 0.7576 |
| 0.0 | 1.0 | 440 | 0.5724 | 0.4276 | 0.4545 | 0.6818 | 0.5530 | 0.4545 | 0.6818 | 0.5530 |
