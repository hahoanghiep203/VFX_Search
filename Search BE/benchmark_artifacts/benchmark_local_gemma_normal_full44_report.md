# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 5.12s
- Best by Avg Score: wS=0.0, wK=1.0, score=0.6585
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9318

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.6291 | 0.3709 | 0.9318 | 0.9773 | 0.9545 | 0.9318 | 0.9773 | 0.9545 |
| 0.7 | 0.3 | 44 | 0.6186 | 0.3814 | 0.8636 | 0.9773 | 0.9129 | 0.8636 | 0.9773 | 0.9129 |
| 0.5 | 0.5 | 44 | 0.6178 | 0.3822 | 0.6136 | 0.7500 | 0.6958 | 0.6136 | 0.7500 | 0.6958 |
| 0.3 | 0.7 | 44 | 0.6284 | 0.3716 | 0.3409 | 0.5682 | 0.4583 | 0.3409 | 0.5682 | 0.4583 |
| 0.0 | 1.0 | 44 | 0.6585 | 0.3415 | 0.0909 | 0.2045 | 0.1625 | 0.0909 | 0.2045 | 0.1625 |
