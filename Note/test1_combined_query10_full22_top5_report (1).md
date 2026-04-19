# test1 Combined Benchmark Report

This file combines the 3 benchmark outputs into one place:
- Query10 benchmark
- Full22 benchmark
- Top5 intent-weight comparison

## Query10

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
- Duration: 431.61s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6791
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=1.0000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.6791 | 0.3209 | 0.9000 | 1.0000 | 0.9500 | 1.0000 | 1.0000 | 1.0000 |
| 0.7 | 0.3 | 100 | 0.6381 | 0.3619 | 0.7000 | 0.8000 | 0.8000 | 0.9000 | 1.0000 | 0.9333 |
| 0.5 | 0.5 | 100 | 0.6170 | 0.3830 | 0.6000 | 0.8000 | 0.7000 | 0.8000 | 1.0000 | 0.9000 |
| 0.3 | 0.7 | 100 | 0.6056 | 0.3944 | 0.4000 | 0.7000 | 0.5583 | 0.9000 | 0.9000 | 0.9250 |
| 0.0 | 1.0 | 100 | 0.5978 | 0.4022 | 0.3000 | 0.5000 | 0.3833 | 0.6000 | 0.9000 | 0.7500 |

## Extended-10-Queries Suite
- Queries: 10
- Repeats: 10
- Total runs: 500
- Duration: 371.79s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6896
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.6896 | 0.3104 | 0.7000 | 0.8000 | 0.7700 | 0.9000 | 1.0000 | 0.9333 |
| 0.7 | 0.3 | 100 | 0.6425 | 0.3575 | 0.7000 | 0.8000 | 0.7700 | 0.9000 | 0.9000 | 0.9250 |
| 0.5 | 0.5 | 100 | 0.6131 | 0.3869 | 0.7000 | 0.9000 | 0.7667 | 0.9000 | 0.9000 | 0.9250 |
| 0.3 | 0.7 | 100 | 0.5869 | 0.4131 | 0.6000 | 0.8000 | 0.7000 | 0.8000 | 0.9000 | 0.8500 |
| 0.0 | 1.0 | 100 | 0.5623 | 0.4377 | 0.4000 | 0.5000 | 0.4833 | 0.6000 | 0.6000 | 0.6250 |

## Noisy-10-Queries Suite
- Queries: 10
- Repeats: 10
- Total runs: 500
- Duration: 392.25s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.5754
- Best by Relaxed Hit@1: wS=0.7, wK=0.3, hit@1=1.0000

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.5754 | 0.4246 | 0.7000 | 0.9000 | 0.7833 | 0.8000 | 0.9000 | 0.8500 |
| 0.7 | 0.3 | 100 | 0.5661 | 0.4339 | 0.7000 | 0.9000 | 0.8000 | 1.0000 | 1.0000 | 1.0000 |
| 0.5 | 0.5 | 100 | 0.5609 | 0.4391 | 0.6000 | 0.7000 | 0.7000 | 0.9000 | 1.0000 | 0.9500 |
| 0.3 | 0.7 | 100 | 0.5615 | 0.4385 | 0.4000 | 0.6000 | 0.5700 | 0.8000 | 1.0000 | 0.8667 |
| 0.0 | 1.0 | 100 | 0.5697 | 0.4303 | 0.3000 | 0.5000 | 0.4283 | 0.6000 | 1.0000 | 0.7500 |

## Full22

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
- Duration: 694.82s
- Best by Avg Score: wS=0.0, wK=1.0, score=0.6069
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.9545

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 440 | 0.6026 | 0.3974 | 0.9545 | 0.9545 | 0.9659 | 0.9545 | 0.9545 | 0.9659 |
| 0.7 | 0.3 | 440 | 0.5917 | 0.4083 | 0.9091 | 0.9545 | 0.9318 | 0.9091 | 0.9545 | 0.9318 |
| 0.5 | 0.5 | 440 | 0.5893 | 0.4107 | 0.5909 | 0.8636 | 0.7455 | 0.5909 | 0.8636 | 0.7455 |
| 0.3 | 0.7 | 440 | 0.5938 | 0.4062 | 0.4545 | 0.7727 | 0.6023 | 0.4545 | 0.7727 | 0.6023 |
| 0.0 | 1.0 | 440 | 0.6069 | 0.3931 | 0.1818 | 0.5000 | 0.3561 | 0.1818 | 0.5000 | 0.3561 |

## Top5

- Intents: 5
- Weight variations: 5
- Total runs: 25
- Provider/Model: google_ai_studio / gemma-4-31b-it
- Avg translate time: 2.1679s
- Avg search time: 0.0085s
- Avg total time: 2.1763s

## Intent Prompts

- Fire Projectile: A fast red-orange fireball projectile with sparks and a long flame trail.
- Blue Shield Defense: A defensive blue energy shield dome expanding around the player.
- Electric Beam: A rapid blue electric directional beam strike with bright impact.
- Earth Eruption: A ground eruption where rocky earth spikes burst upward with dust.
- Arcane Portal: A magical yellow arcane portal with rotating ring and vertical light column.

## Side-by-side by Intent and Weight

| Intent | Prompt | wS | wK | Translate(s) | Search(s) | Total(s) | Top 5 (ID, Score, Dist) |
|---|---|---:|---:|---:|---:|---:|---|
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 1.0 | 0.0 | 2.4611 | 0.0088 | 2.4699 | 1.FX_Fireball (s=0.772, d=0.228); 2.vfx_FireAttack_lite_v1_orange (s=0.730, d=0.270); 3.FX_Orange_Slash_1 (s=0.708, d=0.292); 4.vfx_GroundSlash_v1_green (s=0.700, d=0.300); 5.FX_Greenlight_shrink (s=0.699, d=0.301) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.7 | 0.3 | 2.4611 | 0.0069 | 2.4680 | 1.FX_Fireball (s=0.754, d=0.246); 2.vfx_FireAttack_lite_v1_orange (s=0.737, d=0.263); 3.FX_Orange_Slash_1 (s=0.692, d=0.308); 4.vfx_FireTornadoTest_v1 (s=0.687, d=0.313); 5.Shield01_Blue (s=0.681, d=0.319) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.5 | 0.5 | 2.4611 | 0.0065 | 2.4677 | 1.FX_Fireball (s=0.743, d=0.257); 2.vfx_FireAttack_lite_v1_orange (s=0.742, d=0.258); 3.vfx_FireTornadoTest_v1 (s=0.697, d=0.303); 4.vfx_Hit_v2 (s=0.684, d=0.316); 5.FX_Orange_Slash_1 (s=0.681, d=0.319) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.3 | 0.7 | 2.4611 | 0.0091 | 2.4703 | 1.vfx_FireAttack_lite_v1_orange (s=0.747, d=0.253); 2.FX_Fireball (s=0.731, d=0.269); 3.vfx_FireTornadoTest_v1 (s=0.707, d=0.293); 4.vfx_Hit_v2 (s=0.689, d=0.311); 5.Shield01_Blue (s=0.677, d=0.323) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.0 | 1.0 | 2.4611 | 0.0088 | 2.4700 | 1.vfx_FireAttack_lite_v1_orange (s=0.755, d=0.245); 2.vfx_FireTornadoTest_v1 (s=0.723, d=0.277); 3.FX_Fireball (s=0.714, d=0.286); 4.vfx_Water_Burst_v1 (s=0.701, d=0.299); 5.vfx_Hit_v2 (s=0.696, d=0.304) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 1.0 | 0.0 | 2.1511 | 0.0147 | 2.1658 | 1.FX_LootDrop_Blue (s=0.682, d=0.318); 2.vfx_StylizedBeam_v2 (s=0.678, d=0.322); 3.Shield01_Blue (s=0.677, d=0.323); 4.vfx_ArcanePortal_v11_Yellow (s=0.642, d=0.358); 5.FX_Weapon Effect (s=0.638, d=0.362) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.7 | 0.3 | 2.1511 | 0.0141 | 2.1652 | 1.Shield01_Blue (s=0.653, d=0.347); 2.vfx_StylizedBeam_v2 (s=0.635, d=0.365); 3.FX_LootDrop_Blue (s=0.630, d=0.370); 4.vfx_Hit_v2 (s=0.603, d=0.397); 5.vfx_ArcanePortal_v11_Yellow (s=0.603, d=0.397) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.5 | 0.5 | 2.1511 | 0.0140 | 2.1652 | 1.Shield01_Blue (s=0.637, d=0.363); 2.vfx_StylizedBeam_v2 (s=0.606, d=0.394); 3.FX_LootDrop_Blue (s=0.596, d=0.404); 4.vfx_Water_Burst_v1 (s=0.590, d=0.410); 5.vfx_Hit_v2 (s=0.587, d=0.413) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.3 | 0.7 | 2.1511 | 0.0125 | 2.1636 | 1.Shield01_Blue (s=0.621, d=0.379); 2.vfx_Water_Burst_v1 (s=0.593, d=0.407); 3.vfx_StylizedBeam_v2 (s=0.577, d=0.423); 4.vfx_FireAttack_lite_v1_orange (s=0.574, d=0.426); 5.vfx_IceAttack01_v1 (s=0.572, d=0.428) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.0 | 1.0 | 2.1511 | 0.0127 | 2.1638 | 1.Shield01_Blue (s=0.597, d=0.403); 2.vfx_Water_Burst_v1 (s=0.597, d=0.403); 3.vfx_FireAttack_lite_v1_orange (s=0.563, d=0.437); 4.vfx_IceAttack01_v1 (s=0.558, d=0.442); 5.vfx_Hit_v2 (s=0.547, d=0.453) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 1.0 | 0.0 | 1.7530 | 0.0064 | 1.7594 | 1.vfx_StylizedBeam_v2 (s=0.696, d=0.304); 2.FX_LootDrop_Blue (s=0.661, d=0.339); 3.vfx_ElectricityDirectional_v2_01 (s=0.660, d=0.340); 4.FX_Greenlight_shrink (s=0.656, d=0.344); 5.FX_LightPillar (s=0.636, d=0.364) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.7 | 0.3 | 1.7530 | 0.0067 | 1.7597 | 1.vfx_StylizedBeam_v2 (s=0.686, d=0.314); 2.FX_LootDrop_Blue (s=0.655, d=0.345); 3.vfx_ElectricityDirectional_v2_01 (s=0.655, d=0.345); 4.FX_Purple_Hit_02 (s=0.632, d=0.368); 5.FX_Greenlight_shrink (s=0.630, d=0.370) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.5 | 0.5 | 1.7530 | 0.0069 | 1.7600 | 1.vfx_StylizedBeam_v2 (s=0.680, d=0.320); 2.vfx_ElectricityDirectional_v2_01 (s=0.651, d=0.349); 3.FX_LootDrop_Blue (s=0.650, d=0.350); 4.FX_Purple_Hit_02 (s=0.640, d=0.360); 5.FX_LightPillar (s=0.626, d=0.374) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.3 | 0.7 | 1.7530 | 0.0067 | 1.7597 | 1.vfx_StylizedBeam_v2 (s=0.674, d=0.326); 2.FX_Purple_Hit_02 (s=0.647, d=0.353); 3.vfx_ElectricityDirectional_v2_01 (s=0.647, d=0.353); 4.FX_LootDrop_Blue (s=0.646, d=0.354); 5.vfxgraph_Earthbender_v1 (s=0.639, d=0.361) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.0 | 1.0 | 1.7530 | 0.0067 | 1.7597 | 1.vfxgraph_Earthbender_v1 (s=0.669, d=0.331); 2.vfx_StylizedBeam_v2 (s=0.665, d=0.335); 3.vfx_IceAttack01_v1 (s=0.660, d=0.340); 4.FX_Purple_Hit_02 (s=0.659, d=0.341); 5.vfx_Water_Burst_v1 (s=0.648, d=0.352) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 1.0 | 0.0 | 2.0371 | 0.0066 | 2.0437 | 1.vfxgraph_Earthbender_v1 (s=0.672, d=0.328); 2.FX_Purple_Hit_02 (s=0.646, d=0.354); 3.vfx_FireAttack_lite_v1_orange (s=0.630, d=0.370); 4.vfx_IceAttack01_v1 (s=0.625, d=0.375); 5.FX_Green_Hit (s=0.620, d=0.380) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.7 | 0.3 | 2.0371 | 0.0065 | 2.0436 | 1.vfxgraph_Earthbender_v1 (s=0.661, d=0.339); 2.vfx_FireAttack_lite_v1_orange (s=0.631, d=0.369); 3.vfx_IceAttack01_v1 (s=0.619, d=0.381); 4.vfx_Water_Burst_v1 (s=0.619, d=0.381); 5.vfx_Hit_v2 (s=0.616, d=0.384) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.5 | 0.5 | 2.0371 | 0.0066 | 2.0438 | 1.vfxgraph_Earthbender_v1 (s=0.654, d=0.346); 2.vfx_FireAttack_lite_v1_orange (s=0.633, d=0.367); 3.vfx_Water_Burst_v1 (s=0.626, d=0.374); 4.vfx_Hit_v2 (s=0.615, d=0.385); 5.vfx_IceAttack01_v1 (s=0.615, d=0.385) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.3 | 0.7 | 2.0371 | 0.0067 | 2.0438 | 1.vfxgraph_Earthbender_v1 (s=0.647, d=0.353); 2.vfx_FireAttack_lite_v1_orange (s=0.634, d=0.366); 3.vfx_Water_Burst_v1 (s=0.633, d=0.367); 4.vfx_Hit_v2 (s=0.615, d=0.385); 5.Shield01_Blue (s=0.613, d=0.387) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.0 | 1.0 | 2.0371 | 0.0063 | 2.0434 | 1.vfx_Water_Burst_v1 (s=0.643, d=0.357); 2.vfx_FireAttack_lite_v1_orange (s=0.636, d=0.364); 3.vfxgraph_Earthbender_v1 (s=0.636, d=0.364); 4.Shield01_Blue (s=0.614, d=0.386); 5.vfx_Hit_v2 (s=0.614, d=0.386) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 1.0 | 0.0 | 2.4369 | 0.0093 | 2.4462 | 1.vfx_ArcanePortal_v11_Yellow (s=0.718, d=0.282); 2.FX_LightPillar (s=0.673, d=0.327); 3.FX_Magic Door_Gold (s=0.667, d=0.333); 4.FX_Greenlight_shrink (s=0.665, d=0.335); 5.vfx_GroundSlash_v1_green (s=0.655, d=0.345) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.7 | 0.3 | 2.4369 | 0.0065 | 2.4434 | 1.vfx_ArcanePortal_v11_Yellow (s=0.701, d=0.299); 2.vfx_GroundSlash_v1_green (s=0.677, d=0.323); 3.FX_Magic Door_Gold (s=0.672, d=0.328); 4.FX_LightPillar (s=0.668, d=0.332); 5.FX_Greenlight_shrink (s=0.659, d=0.341) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.5 | 0.5 | 2.4369 | 0.0073 | 2.4442 | 1.vfx_GroundSlash_v1_green (s=0.692, d=0.308); 2.vfx_ArcanePortal_v11_Yellow (s=0.690, d=0.310); 3.FX_Magic Door_Gold (s=0.676, d=0.324); 4.FX_LightPillar (s=0.665, d=0.335); 5.FX_Greenlight_shrink (s=0.656, d=0.344) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.3 | 0.7 | 2.4369 | 0.0079 | 2.4448 | 1.vfx_GroundSlash_v1_green (s=0.707, d=0.293); 2.FX_Magic Door_Gold (s=0.680, d=0.320); 3.vfx_ArcanePortal_v11_Yellow (s=0.678, d=0.322); 4.FX_LightPillar (s=0.662, d=0.338); 5.vfx_StylizedOrb_v2_Pink (s=0.659, d=0.341) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.0 | 1.0 | 2.4369 | 0.0068 | 2.4437 | 1.vfx_GroundSlash_v1_green (s=0.729, d=0.271); 2.FX_Magic Door_Gold (s=0.686, d=0.314); 3.vfx_StylizedOrb_v2_Pink (s=0.671, d=0.329); 4.vfx_ArcanePortal_v11_Yellow (s=0.661, d=0.339); 5.FX_PinkCross_Up (s=0.658, d=0.342) |

## Weight Timing Summary

| wS | wK | Runs | Avg Translate(s) | Avg Search(s) | Avg Total(s) |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 5 | 2.1679 | 0.0091 | 2.1770 |
| 0.7 | 0.3 | 5 | 2.1679 | 0.0081 | 2.1760 |
| 0.5 | 0.5 | 5 | 2.1679 | 0.0083 | 2.1762 |
| 0.3 | 0.7 | 5 | 2.1679 | 0.0086 | 2.1764 |
| 0.0 | 1.0 | 5 | 2.1679 | 0.0083 | 2.1761 |
