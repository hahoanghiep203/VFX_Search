# Full Workflow Testing Report

Regenerated from full_workflow_raw_results.json

## Run Summary
- Provider: google_ai_studio
- Model: gemma-4-31b-it
- Queries: 10
- Weight pairs: 5
- Repeats per query-weight pair: 10
- Total search runs: 500
- Benchmark duration (seconds): 444.59

## Overall Metrics
- Avg Top1 Score: 0.5979
- Avg Top1 Distance: 0.4021
- Std Top1 Score: 0.0660

## Average by Weight Pair
| wS | wK | Runs | Avg Top1 Score | Avg Top1 Distance | Std Score |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.5979 | 0.4021 | 0.0660 |
| 0.7 | 0.3 | 100 | 0.5979 | 0.4021 | 0.0660 |
| 0.5 | 0.5 | 100 | 0.5979 | 0.4021 | 0.0660 |
| 0.3 | 0.7 | 100 | 0.5979 | 0.4021 | 0.0660 |
| 0.0 | 1.0 | 100 | 0.5979 | 0.4021 | 0.0660 |

## Best Result Per Query
| Query Type | Query | Best wS | Best wK | Avg Top1 Score | Avg Top1 Distance | Most Frequent Top1 |
|---|---|---:|---:|---:|---:|---|
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 1.0 | 0.0 | 0.6616 | 0.3384 | vfx_Water_Burst_v1 |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 1.0 | 0.0 | 0.5392 | 0.4608 | FX_Fireball |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 1.0 | 0.0 | 0.6630 | 0.3370 | FX_Magic Door_Gold |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 1.0 | 0.0 | 0.5410 | 0.4590 | FX_PinkCross_Up |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 1.0 | 0.0 | 0.6968 | 0.3032 | FX_Weapon Effect |
| simple | blue shield | 1.0 | 0.0 | 0.6449 | 0.3551 | Shield01_Blue |
| simple | fireball | 1.0 | 0.0 | 0.5304 | 0.4696 | vfx_FireAttack_lite_v1_orange |
| simple | green hit | 1.0 | 0.0 | 0.6124 | 0.3876 | vfx_Water_Burst_v1 |
| simple | ice burst | 1.0 | 0.0 | 0.4891 | 0.5109 | vfx_IceAttack01_v1 |
| simple | light pillar | 1.0 | 0.0 | 0.6007 | 0.3993 | FX_LightPillar |

## Observations
- All weight pairs produce identical averages in this run.
- This indicates only one effective scoring channel is active for these benchmark queries.
- Score formula used: score = max(0, min(1, 1 - top1_distance)).

