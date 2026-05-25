# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 2407.00s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.8792
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9318

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.8792 | 0.1208 | 0.9318 | 1.0000 | 0.9659 | 0.9318 | 1.0000 | 0.9659 |
| 0.7 | 0.3 | 44 | 0.7474 | 0.2526 | 0.9091 | 0.9773 | 0.9489 | 0.9091 | 0.9773 | 0.9489 |
| 0.5 | 0.5 | 44 | 0.6728 | 0.3272 | 0.5000 | 0.7727 | 0.6576 | 0.5000 | 0.7727 | 0.6576 |
| 0.3 | 0.7 | 44 | 0.6160 | 0.3840 | 0.2727 | 0.4091 | 0.3417 | 0.2727 | 0.4091 | 0.3417 |
| 0.0 | 1.0 | 44 | 0.5486 | 0.4514 | 0.1364 | 0.2500 | 0.1875 | 0.1364 | 0.2500 | 0.1875 |
