# Independent exact-asset check

Five queries fixed before captioning, each scored against all 209 renderable effects. Same query text, menu labels and cached Qwen query vectors as the pilot. Separate from the generated full-library self-retrieval benchmark.

| Semantic/K weights | Hit@1 | Hit@3 | MRR@5 |
|---|---:|---:|---:|
| 1.0/0.0 | 3/5 | 4/5 | 0.707 |
| 0.7/0.3 | 3/5 | 3/5 | 0.600 |
| 0.5/0.5 | 3/5 | 3/5 | 0.600 |
| 0.3/0.7 | 3/5 | 3/5 | 0.600 |
| 0.0/1.0 | 0/5 | 0/5 | 0.000 |

Semantic-only ranks:

- Rank 1: A broad orange burst with sparks and dusty brown smoke spreading out along the ground.
- Rank 5: A narrow upright column of chunky yellow and white glowing puffs rising from one spot.
- Rank 1: A compact green circular emblem made of many tiny bright specks.
- Rank 1: Thin jagged purple electrical branches flicker around a bright violet center.
- Rank 3: A horizontal row of upright cyan luminous bands with space between them.
