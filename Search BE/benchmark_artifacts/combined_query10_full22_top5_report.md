# Search BE Combined Benchmark Report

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
- Duration: 866.75s
- Best by Avg Score: wS=1.0, wK=0.0, score=0.6499
- Best by Relaxed Hit@1: wS=1.0, wK=0.0, hit@1=0.6818

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 440 | 0.6499 | 0.3501 | 0.6818 | 0.7727 | 0.7311 | 0.6818 | 0.7727 | 0.7311 |
| 0.7 | 0.3 | 440 | 0.6152 | 0.3848 | 0.6364 | 0.9091 | 0.7742 | 0.6364 | 0.9091 | 0.7742 |
| 0.5 | 0.5 | 440 | 0.5950 | 0.4050 | 0.6818 | 0.9091 | 0.7955 | 0.6818 | 0.9091 | 0.7955 |
| 0.3 | 0.7 | 440 | 0.5810 | 0.4190 | 0.6818 | 0.8636 | 0.7576 | 0.6818 | 0.8636 | 0.7576 |
| 0.0 | 1.0 | 440 | 0.5724 | 0.4276 | 0.4545 | 0.6818 | 0.5530 | 0.4545 | 0.6818 | 0.5530 |

## Top5

- Intents: 5
- Weight variations: 5
- Total runs: 25
- Provider/Model: google_ai_studio / gemma-4-31b-it
- Avg translate time: 45.9821s
- Avg search time: 0.0075s
- Avg total time: 45.9896s

## Intent Prompts

- Fire Projectile: A fast red-orange fireball projectile with sparks and a long flame trail.
- Blue Shield Defense: A defensive blue energy shield dome expanding around the player.
- Electric Beam: A rapid blue electric directional beam strike with bright impact.
- Earth Eruption: A ground eruption where rocky earth spikes burst upward with dust.
- Arcane Portal: A magical yellow arcane portal with rotating ring and vertical light column.

## Side-by-side by Intent and Weight

| Intent | Prompt | wS | wK | Translate(s) | Search(s) | Total(s) | Top 5 (ID, Score, Dist) |
|---|---|---:|---:|---:|---:|---:|---|
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 1.0 | 0.0 | 48.4405 | 0.0080 | 48.4485 | 1.FX_Fireball (s=0.790, d=0.210); 2.vfx_FireAttack_lite_v1_orange (s=0.705, d=0.295); 3.vfx_StylizedOrb_v2_Pink (s=0.703, d=0.297); 4.vfx_StylizedBeam_v2 (s=0.693, d=0.307); 5.vfx_FireTornadoTest_v1 (s=0.687, d=0.313) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.7 | 0.3 | 48.4405 | 0.0079 | 48.4484 | 1.FX_Fireball (s=0.658, d=0.342); 2.vfx_FireAttack_lite_v1_orange (s=0.599, d=0.401); 3.vfx_FireTornadoTest_v1 (s=0.587, d=0.413); 4.Shield01_Blue (s=0.561, d=0.439); 5.FX_Greenlight_shrink (s=0.560, d=0.440) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.5 | 0.5 | 48.4405 | 0.0083 | 48.4487 | 1.FX_Fireball (s=0.571, d=0.429); 2.vfx_FireAttack_lite_v1_orange (s=0.528, d=0.472); 3.vfx_FireTornadoTest_v1 (s=0.521, d=0.479); 4.Shield01_Blue (s=0.482, d=0.518); 5.vfx_Hit_v2 (s=0.481, d=0.519) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.3 | 0.7 | 48.4405 | 0.0077 | 48.4482 | 1.FX_Fireball (s=0.483, d=0.517); 2.vfx_FireAttack_lite_v1_orange (s=0.458, d=0.542); 3.vfx_FireTornadoTest_v1 (s=0.454, d=0.546); 4.FX_LightPillar (s=0.413, d=0.587); 5.vfx_Water_Burst_v1 (s=0.410, d=0.590) |
| Fire Projectile | A fast red-orange fireball projectile with sparks and a long flame trail. | 0.0 | 1.0 | 48.4405 | 0.0083 | 48.4488 | 1.vfx_FireTornadoTest_v1 (s=0.355, d=0.645); 2.vfx_FireAttack_lite_v1_orange (s=0.352, d=0.648); 3.FX_Fireball (s=0.351, d=0.649); 4.FX_Weapon Effect (s=0.343, d=0.657); 5.FX_Orange_Slash_1 (s=0.338, d=0.662) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 1.0 | 0.0 | 36.6456 | 0.0060 | 36.6516 | 1.Shield01_Blue (s=0.699, d=0.301); 2.vfx_StylizedBeam_v2 (s=0.687, d=0.313); 3.vfx_ArcanePortal_v11_Yellow (s=0.641, d=0.359); 4.vfx_ElectricityDirectional_v2_01 (s=0.639, d=0.361); 5.vfx_GroundSlash_v1_green (s=0.638, d=0.362) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.7 | 0.3 | 36.6456 | 0.0056 | 36.6513 | 1.Shield01_Blue (s=0.665, d=0.335); 2.vfx_StylizedBeam_v2 (s=0.652, d=0.348); 3.vfx_ArcanePortal_v11_Yellow (s=0.611, d=0.389); 4.vfx_Water_Burst_v1 (s=0.606, d=0.394); 5.vfx_ElectricityDirectional_v2_01 (s=0.600, d=0.400) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.5 | 0.5 | 36.6456 | 0.0056 | 36.6513 | 1.Shield01_Blue (s=0.642, d=0.358); 2.vfx_StylizedBeam_v2 (s=0.628, d=0.372); 3.vfx_Water_Burst_v1 (s=0.604, d=0.396); 4.vfx_ArcanePortal_v11_Yellow (s=0.591, d=0.409); 5.vfx_IceAttack01_v1 (s=0.588, d=0.412) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.3 | 0.7 | 36.6456 | 0.0057 | 36.6513 | 1.Shield01_Blue (s=0.619, d=0.381); 2.vfx_StylizedBeam_v2 (s=0.605, d=0.395); 3.vfx_Water_Burst_v1 (s=0.601, d=0.399); 4.vfx_IceAttack01_v1 (s=0.583, d=0.417); 5.vfx_ArcanePortal_v11_Yellow (s=0.570, d=0.430) |
| Blue Shield Defense | A defensive blue energy shield dome expanding around the player. | 0.0 | 1.0 | 36.6456 | 0.0055 | 36.6511 | 1.vfx_Water_Burst_v1 (s=0.597, d=0.403); 2.Shield01_Blue (s=0.585, d=0.415); 3.FX_Purple_Hit_02 (s=0.576, d=0.424); 4.vfx_IceAttack01_v1 (s=0.575, d=0.425); 5.vfx_StylizedBeam_v2 (s=0.569, d=0.431) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 1.0 | 0.0 | 47.1018 | 0.0080 | 47.1098 | 1.vfx_StylizedBeam_v2 (s=0.721, d=0.279); 2.vfx_ElectricityDirectional_v2_01 (s=0.680, d=0.320); 3.FX_Greenlight_shrink (s=0.640, d=0.360); 4.Shield01_Blue (s=0.634, d=0.366); 5.FX_Fireball (s=0.624, d=0.376) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.7 | 0.3 | 47.1018 | 0.0079 | 47.1096 | 1.vfx_StylizedBeam_v2 (s=0.616, d=0.384); 2.vfx_ElectricityDirectional_v2_01 (s=0.597, d=0.403); 3.FX_Greenlight_shrink (s=0.541, d=0.459); 4.vfx_Water_Burst_v1 (s=0.530, d=0.470); 5.Shield01_Blue (s=0.526, d=0.474) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.5 | 0.5 | 47.1018 | 0.0080 | 47.1097 | 1.vfx_StylizedBeam_v2 (s=0.545, d=0.455); 2.vfx_ElectricityDirectional_v2_01 (s=0.541, d=0.459); 3.FX_Greenlight_shrink (s=0.475, d=0.525); 4.vfx_Water_Burst_v1 (s=0.467, d=0.533); 5.FX_LightPillar (s=0.463, d=0.537) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.3 | 0.7 | 47.1018 | 0.0079 | 47.1097 | 1.vfx_ElectricityDirectional_v2_01 (s=0.485, d=0.515); 2.vfx_StylizedBeam_v2 (s=0.475, d=0.525); 3.FX_Purple_Hit_02 (s=0.422, d=0.578); 4.FX_LightPillar (s=0.416, d=0.584); 5.FX_Greenlight_shrink (s=0.410, d=0.590) |
| Electric Beam | A rapid blue electric directional beam strike with bright impact. | 0.0 | 1.0 | 47.1018 | 0.0083 | 47.1101 | 1.vfx_ElectricityDirectional_v2_01 (s=0.402, d=0.598); 2.FX_Purple_Hit_02 (s=0.389, d=0.611); 3.vfx_StylizedBeam_v2 (s=0.370, d=0.630); 4.FX_LightPillar (s=0.347, d=0.653); 5.FX_PinkCross_Up (s=0.339, d=0.661) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 1.0 | 0.0 | 55.4664 | 0.0080 | 55.4744 | 1.FX_Green_Hit (s=0.650, d=0.350); 2.vfxgraph_Earthbender_v1 (s=0.641, d=0.359); 3.vfx_FireAttack_lite_v1_orange (s=0.628, d=0.372); 4.vfx_Water_Burst_v1 (s=0.618, d=0.382); 5.vfx_StylizedBeam_v2 (s=0.618, d=0.382) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.7 | 0.3 | 55.4664 | 0.0076 | 55.4740 | 1.FX_Green_Hit (s=0.562, d=0.438); 2.FX_Fireball (s=0.551, d=0.449); 3.vfxgraph_Earthbender_v1 (s=0.550, d=0.450); 4.FX_Greenlight_shrink (s=0.549, d=0.451); 5.vfx_FireAttack_lite_v1_orange (s=0.548, d=0.452) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.5 | 0.5 | 55.4664 | 0.0080 | 55.4743 | 1.FX_LightPillar (s=0.509, d=0.491); 2.FX_Fireball (s=0.508, d=0.492); 3.FX_Greenlight_shrink (s=0.504, d=0.496); 4.FX_Green_Hit (s=0.503, d=0.497); 5.vfx_FireAttack_lite_v1_orange (s=0.495, d=0.505) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.3 | 0.7 | 55.4664 | 0.0081 | 55.4745 | 1.FX_LightPillar (s=0.481, d=0.519); 2.FX_Weapon Effect (s=0.467, d=0.533); 3.FX_Fireball (s=0.465, d=0.535); 4.FX_Greenlight_shrink (s=0.460, d=0.540); 5.FX_Green_Hit (s=0.444, d=0.556) |
| Earth Eruption | A ground eruption where rocky earth spikes burst upward with dust. | 0.0 | 1.0 | 55.4664 | 0.0085 | 55.4749 | 1.FX_Weapon Effect (s=0.453, d=0.547); 2.FX_LightPillar (s=0.438, d=0.562); 3.FX_Purple_Hit_02 (s=0.408, d=0.592); 4.FX_Fireball (s=0.402, d=0.598); 5.FX_Greenlight_shrink (s=0.393, d=0.607) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 1.0 | 0.0 | 42.2561 | 0.0077 | 42.2639 | 1.vfx_ArcanePortal_v11_Yellow (s=0.723, d=0.277); 2.FX_Greenlight_shrink (s=0.662, d=0.338); 3.FX_LightPillar (s=0.654, d=0.346); 4.vfx_FireTornadoTest_v1 (s=0.652, d=0.348); 5.vfx_StylizedOrb_v2_Pink (s=0.650, d=0.350) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.7 | 0.3 | 42.2561 | 0.0078 | 42.2639 | 1.FX_Greenlight_shrink (s=0.648, d=0.352); 2.FX_LightPillar (s=0.645, d=0.355); 3.FX_PinkCross_Up (s=0.635, d=0.365); 4.vfx_ArcanePortal_v11_Yellow (s=0.628, d=0.372); 5.FX_Fireball (s=0.625, d=0.375) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.5 | 0.5 | 42.2561 | 0.0074 | 42.2636 | 1.FX_LightPillar (s=0.640, d=0.360); 2.FX_Greenlight_shrink (s=0.639, d=0.361); 3.FX_PinkCross_Up (s=0.627, d=0.373); 4.FX_Fireball (s=0.618, d=0.382); 5.vfx_ElectricityDirectional_v2_01 (s=0.612, d=0.388) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.3 | 0.7 | 42.2561 | 0.0078 | 42.2639 | 1.FX_LightPillar (s=0.634, d=0.366); 2.FX_Greenlight_shrink (s=0.630, d=0.370); 3.FX_PinkCross_Up (s=0.620, d=0.380); 4.FX_Fireball (s=0.611, d=0.389); 5.FX_Magic Door_Gold (s=0.608, d=0.392) |
| Arcane Portal | A magical yellow arcane portal with rotating ring and vertical light column. | 0.0 | 1.0 | 42.2561 | 0.0077 | 42.2638 | 1.FX_Magic Door_Gold (s=0.654, d=0.346); 2.FX_LightPillar (s=0.625, d=0.375); 3.FX_Greenlight_shrink (s=0.616, d=0.384); 4.FX_PinkCross_Up (s=0.608, d=0.392); 5.FX_Fireball (s=0.601, d=0.399) |

## Weight Timing Summary

| wS | wK | Runs | Avg Translate(s) | Avg Search(s) | Avg Total(s) |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 5 | 45.9821 | 0.0076 | 45.9896 |
| 0.7 | 0.3 | 5 | 45.9821 | 0.0074 | 45.9894 |
| 0.5 | 0.5 | 5 | 45.9821 | 0.0075 | 45.9895 |
| 0.3 | 0.7 | 5 | 45.9821 | 0.0074 | 45.9895 |
| 0.0 | 1.0 | 5 | 45.9821 | 0.0077 | 45.9897 |
