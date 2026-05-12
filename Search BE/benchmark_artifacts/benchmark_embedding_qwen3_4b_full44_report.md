# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 47.54s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.8697
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9091

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.8697 | 0.1303 | 0.9091 | 0.9773 | 0.9439 | 0.9091 | 0.9773 | 0.9439 |
| 0.7 | 0.3 | 44 | 0.7777 | 0.2223 | 0.8636 | 0.9773 | 0.9186 | 0.8636 | 0.9773 | 0.9186 |
| 0.5 | 0.5 | 44 | 0.7204 | 0.2796 | 0.6591 | 0.8182 | 0.7424 | 0.6591 | 0.8182 | 0.7424 |
| 0.3 | 0.7 | 44 | 0.6725 | 0.3275 | 0.2955 | 0.5909 | 0.4383 | 0.2955 | 0.5909 | 0.4383 |
| 0.0 | 1.0 | 44 | 0.6192 | 0.3808 | 0.0909 | 0.1591 | 0.1458 | 0.0909 | 0.1591 | 0.1458 |
