# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 20
- Total runs: 4400
- Duration: 131.65s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.8796
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9545

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 880 | 0.8796 | 0.1204 | 0.9545 | 1.0000 | 0.9773 | 0.9545 | 1.0000 | 0.9773 |
| 0.7 | 0.3 | 880 | 0.7928 | 0.2072 | 0.8636 | 1.0000 | 0.9318 | 0.8636 | 1.0000 | 0.9318 |
| 0.5 | 0.5 | 880 | 0.7432 | 0.2568 | 0.5682 | 0.8182 | 0.6996 | 0.5682 | 0.8182 | 0.6996 |
| 0.3 | 0.7 | 880 | 0.7032 | 0.2968 | 0.3182 | 0.5909 | 0.4879 | 0.3182 | 0.5909 | 0.4879 |
| 0.0 | 1.0 | 880 | 0.6585 | 0.3415 | 0.0909 | 0.2045 | 0.1625 | 0.0909 | 0.2045 | 0.1625 |
