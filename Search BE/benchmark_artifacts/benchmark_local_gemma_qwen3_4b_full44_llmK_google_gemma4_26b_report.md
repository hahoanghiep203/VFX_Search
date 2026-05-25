# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 4839.64s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.8798
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9545

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.8798 | 0.1202 | 0.9545 | 1.0000 | 0.9773 | 0.9545 | 1.0000 | 0.9773 |
| 0.7 | 0.3 | 44 | 0.7534 | 0.2466 | 0.8409 | 0.9773 | 0.9110 | 0.8409 | 0.9773 | 0.9110 |
| 0.5 | 0.5 | 44 | 0.6853 | 0.3147 | 0.4318 | 0.7045 | 0.5686 | 0.4318 | 0.7045 | 0.5686 |
| 0.3 | 0.7 | 44 | 0.6333 | 0.3667 | 0.2955 | 0.3636 | 0.3545 | 0.2955 | 0.3636 | 0.3545 |
| 0.0 | 1.0 | 44 | 0.5756 | 0.4244 | 0.0909 | 0.2273 | 0.1617 | 0.0909 | 0.2273 | 0.1617 |
