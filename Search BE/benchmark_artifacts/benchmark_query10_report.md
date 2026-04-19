# Search BE Benchmark Plus

## Recommended Benchmark
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Stability: repeat with fixed config and inspect std
- Robustness: add typo/noisy query suite to test resilience
- Cost/runtime: total run time and translation call count

## Baseline-10-Queries Suite
- Queries: 10
- Repeats: 10
- Total runs: 500
- Duration: 414.64s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6927
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.6927 | 0.3073 | 0.9000 | 1.0000 | 0.9500 | 0.9000 | 1.0000 | 0.9500 |
| 0.7 | 0.3 | 100 | 0.6408 | 0.3592 | 0.9000 | 1.0000 | 0.9500 | 0.9000 | 1.0000 | 0.9500 |
| 0.5 | 0.5 | 100 | 0.6116 | 0.3884 | 0.8000 | 0.9000 | 0.8533 | 0.8000 | 0.9000 | 0.8700 |
| 0.3 | 0.7 | 100 | 0.5913 | 0.4087 | 0.6000 | 0.7000 | 0.6500 | 0.7000 | 0.9000 | 0.8000 |
| 0.0 | 1.0 | 100 | 0.5785 | 0.4215 | 0.2000 | 0.6000 | 0.3500 | 0.6000 | 1.0000 | 0.7667 |

## Extended-10-Queries Suite
- Queries: 10
- Repeats: 10
- Total runs: 500
- Duration: 402.07s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6662
- Best by Relaxed Hit@1: wS=0.7, wK=0.3, hit@1=0.8000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.6662 | 0.3338 | 0.4000 | 0.7000 | 0.5333 | 0.7000 | 0.9000 | 0.7833 |
| 0.7 | 0.3 | 100 | 0.6129 | 0.3871 | 0.5000 | 0.7000 | 0.6000 | 0.8000 | 0.9000 | 0.8333 |
| 0.5 | 0.5 | 100 | 0.5792 | 0.4208 | 0.5000 | 0.6000 | 0.5950 | 0.8000 | 0.9000 | 0.8333 |
| 0.3 | 0.7 | 100 | 0.5454 | 0.4546 | 0.5000 | 0.7000 | 0.6083 | 0.8000 | 0.9000 | 0.8333 |
| 0.0 | 1.0 | 100 | 0.5063 | 0.4937 | 0.4000 | 0.7000 | 0.5533 | 0.5000 | 0.8000 | 0.6750 |

## Noisy-10-Queries Suite
- Queries: 10
- Repeats: 10
- Total runs: 500
- Duration: 417.97s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.5746
- Best by Relaxed Hit@1: wS=0.7, wK=0.3, hit@1=0.9000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.5746 | 0.4254 | 0.6000 | 0.9000 | 0.7333 | 0.8000 | 0.9000 | 0.8333 |
| 0.7 | 0.3 | 100 | 0.5587 | 0.4413 | 0.6000 | 1.0000 | 0.7833 | 0.9000 | 1.0000 | 0.9500 |
| 0.5 | 0.5 | 100 | 0.5527 | 0.4473 | 0.4000 | 0.9000 | 0.6000 | 0.8000 | 1.0000 | 0.9000 |
| 0.3 | 0.7 | 100 | 0.5550 | 0.4450 | 0.3000 | 0.5000 | 0.5000 | 0.7000 | 1.0000 | 0.8500 |
| 0.0 | 1.0 | 100 | 0.5604 | 0.4396 | 0.2000 | 0.4000 | 0.3750 | 0.6000 | 0.9000 | 0.7583 |
