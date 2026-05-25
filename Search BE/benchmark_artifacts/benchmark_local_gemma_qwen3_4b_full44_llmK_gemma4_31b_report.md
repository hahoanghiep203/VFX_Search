# Search BE Benchmark — MultiK

## Metrics
- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)
- Retrieval score: average top1 score and distance
- Weight sweep: (wS, wK) from (1,0) to (0,1)

## Full-44-By-ID Suite
- Queries: 44
- Repeats: 1
- Total runs: 220
- Duration: 280.86s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.8799
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9545

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 44 | 0.8799 | 0.1201 | 0.9545 | 1.0000 | 0.9773 | 0.9545 | 1.0000 | 0.9773 |
| 0.7 | 0.3 | 44 | 0.7995 | 0.2005 | 0.8636 | 1.0000 | 0.9280 | 0.8636 | 1.0000 | 0.9280 |
| 0.5 | 0.5 | 44 | 0.7512 | 0.2488 | 0.6818 | 0.8409 | 0.7826 | 0.6818 | 0.8409 | 0.7826 |
| 0.3 | 0.7 | 44 | 0.7111 | 0.2889 | 0.4091 | 0.7045 | 0.5587 | 0.4091 | 0.7045 | 0.5587 |
| 0.0 | 1.0 | 44 | 0.6670 | 0.3330 | 0.1818 | 0.3864 | 0.2792 | 0.1818 | 0.3864 | 0.2792 |
