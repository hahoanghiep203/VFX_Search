# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 8.08s
- Best by Avg Score: wS=0.0, wK=1.0, score=0.6192
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.7955

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.5951 | 0.4049 | 0.7955 | 0.9773 | 0.8795 | 0.7955 | 0.9773 | 0.8795 |
| 0.7 | 0.3 | 44 | 0.5859 | 0.4141 | 0.6591 | 0.8182 | 0.7686 | 0.6591 | 0.8182 | 0.7686 |
| 0.5 | 0.5 | 44 | 0.5866 | 0.4134 | 0.4091 | 0.6591 | 0.5473 | 0.4091 | 0.6591 | 0.5473 |
| 0.3 | 0.7 | 44 | 0.5964 | 0.4036 | 0.1364 | 0.4545 | 0.3163 | 0.1364 | 0.4545 | 0.3163 |
| 0.0 | 1.0 | 44 | 0.6192 | 0.3808 | 0.0909 | 0.1591 | 0.1458 | 0.0909 | 0.1591 | 0.1458 |
