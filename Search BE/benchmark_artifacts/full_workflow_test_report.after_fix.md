# Full Workflow Testing Report

## Run Summary
- Provider: google_ai_studio
- Model: gemma-4-31b-it
- Queries: 10 (5 simple + 5 detailed)
- Weights: 5 pairs
- Repeats per query-weight pair: 10
- Total search runs: 500
- Benchmark duration: 399.03 seconds
- Method note: each query is translated online once, then evaluated for all weight pairs across 10 repeats.
- Semantic query embedding: deterministic hashed text embedding (same dimension as stored S.embedding).

## Step 1 - Remove No VFX Frames
- Checked: 3528
- Kept: 3344
- Removed: 184
- Apply mode: True
- Trash dir: D:\F1\VFXsearch\Unity CLI\VFXData\Frames\_NoVFX_Trash

## Step 2 - Generate S from Frames+Name and Embed into Representation
- Converted effects: 22
- Converted fallback descriptions: 5
- Representation files: 22
- Representation files with S.description: 22
- Representation files with S.embedding: 22

## Step 3 - Search Benchmark Averages
- Score formula: `score = max(0, min(1, 1 - top1_distance))`
- Overall Avg Top1 Score: 0.6358
- Overall Avg Top1 Distance: 0.3642
- Overall Std Top1 Score: 0.0717

### Average by Weight Pair
| wS | wK | Runs | Avg Top1 Score | Avg Top1 Distance | Std Score |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 0.0 | 100 | 0.6927 | 0.3073 | 0.0906 |
| 0.7 | 0.3 | 100 | 0.6465 | 0.3535 | 0.0497 |
| 0.5 | 0.5 | 100 | 0.6250 | 0.3750 | 0.0456 |
| 0.3 | 0.7 | 100 | 0.6102 | 0.3898 | 0.0529 |
| 0.0 | 1.0 | 100 | 0.6045 | 0.3955 | 0.0708 |

### Average by Query and Weight
| Query Type | Query | wS | wK | Runs | Avg Top1 Score | Avg Top1 Distance | Std Score | Most Frequent Top1 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| simple | fireball | 1.0 | 0.0 | 10 | 0.5729 | 0.4271 | 0.0000 | FX_Fireball |
| simple | fireball | 0.7 | 0.3 | 10 | 0.5342 | 0.4658 | 0.0000 | FX_Fireball |
| simple | fireball | 0.5 | 0.5 | 10 | 0.5083 | 0.4917 | 0.0000 | FX_Fireball |
| simple | fireball | 0.3 | 0.7 | 10 | 0.4825 | 0.5175 | 0.0000 | FX_Fireball |
| simple | fireball | 0.0 | 1.0 | 10 | 0.4729 | 0.5271 | 0.0000 | vfx_FireTornadoTest_v1 |
| simple | blue shield | 1.0 | 0.0 | 10 | 0.6118 | 0.3882 | 0.0000 | FX_LootDrop_Blue |
| simple | blue shield | 0.7 | 0.3 | 10 | 0.6172 | 0.3828 | 0.0000 | Shield01_Blue |
| simple | blue shield | 0.5 | 0.5 | 10 | 0.6212 | 0.3788 | 0.0000 | Shield01_Blue |
| simple | blue shield | 0.3 | 0.7 | 10 | 0.6252 | 0.3748 | 0.0000 | Shield01_Blue |
| simple | blue shield | 0.0 | 1.0 | 10 | 0.6312 | 0.3688 | 0.0000 | Shield01_Blue |
| simple | ice burst | 1.0 | 0.0 | 10 | 0.6190 | 0.3810 | 0.0000 | vfx_IceAttack01_v1 |
| simple | ice burst | 0.7 | 0.3 | 10 | 0.6411 | 0.3589 | 0.0000 | vfx_IceAttack01_v1 |
| simple | ice burst | 0.5 | 0.5 | 10 | 0.6558 | 0.3442 | 0.0000 | vfx_IceAttack01_v1 |
| simple | ice burst | 0.3 | 0.7 | 10 | 0.6705 | 0.3295 | 0.0000 | vfx_IceAttack01_v1 |
| simple | ice burst | 0.0 | 1.0 | 10 | 0.6926 | 0.3074 | 0.0000 | vfx_IceAttack01_v1 |
| simple | green hit | 1.0 | 0.0 | 10 | 0.6432 | 0.3568 | 0.0000 | FX_Green_Hit |
| simple | green hit | 0.7 | 0.3 | 10 | 0.6414 | 0.3586 | 0.0000 | FX_Green_Hit |
| simple | green hit | 0.5 | 0.5 | 10 | 0.6403 | 0.3597 | 0.0000 | FX_Green_Hit |
| simple | green hit | 0.3 | 0.7 | 10 | 0.6392 | 0.3608 | 0.0000 | FX_Green_Hit |
| simple | green hit | 0.0 | 1.0 | 10 | 0.6839 | 0.3161 | 0.0000 | vfx_Water_Burst_v1 |
| simple | light pillar | 1.0 | 0.0 | 10 | 0.6532 | 0.3468 | 0.0000 | FX_LightPillar |
| simple | light pillar | 0.7 | 0.3 | 10 | 0.6466 | 0.3534 | 0.0000 | FX_LightPillar |
| simple | light pillar | 0.5 | 0.5 | 10 | 0.6421 | 0.3579 | 0.0000 | FX_LightPillar |
| simple | light pillar | 0.3 | 0.7 | 10 | 0.6377 | 0.3623 | 0.0000 | FX_LightPillar |
| simple | light pillar | 0.0 | 1.0 | 10 | 0.6310 | 0.3690 | 0.0000 | FX_LightPillar |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 1.0 | 0.0 | 10 | 0.6684 | 0.3316 | 0.0000 | FX_Fireball |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 0.7 | 0.3 | 10 | 0.6133 | 0.3867 | 0.0000 | FX_Fireball |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 0.5 | 0.5 | 10 | 0.5766 | 0.4234 | 0.0000 | FX_Fireball |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 0.3 | 0.7 | 10 | 0.5399 | 0.4601 | 0.0000 | FX_Fireball |
| detailed | A fast expanding red fire projectile with sparks that explodes on impact. | 0.0 | 1.0 | 10 | 0.4849 | 0.5151 | 0.0000 | FX_Fireball |
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 1.0 | 0.0 | 10 | 0.6936 | 0.3064 | 0.0000 | Shield01_Blue |
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 0.7 | 0.3 | 10 | 0.6688 | 0.3312 | 0.0000 | Shield01_Blue |
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 0.5 | 0.5 | 10 | 0.6522 | 0.3478 | 0.0000 | Shield01_Blue |
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 0.3 | 0.7 | 10 | 0.6357 | 0.3643 | 0.0000 | Shield01_Blue |
| detailed | A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes. | 0.0 | 1.0 | 10 | 0.6279 | 0.3721 | 0.0000 | vfx_Water_Burst_v1 |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 1.0 | 0.0 | 10 | 0.7977 | 0.2023 | 0.0000 | vfx_ArcanePortal_v11_Yellow |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 0.7 | 0.3 | 10 | 0.6820 | 0.3180 | 0.0000 | vfx_ArcanePortal_v11_Yellow |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 0.5 | 0.5 | 10 | 0.6511 | 0.3489 | 0.0000 | FX_Fireball |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 0.3 | 0.7 | 10 | 0.6299 | 0.3701 | 0.0000 | FX_Fireball |
| detailed | A magical yellow portal with a rotating ground ring and vertical arcane energy column. | 0.0 | 1.0 | 10 | 0.6223 | 0.3777 | 0.0000 | FX_Magic Door_Gold |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 1.0 | 0.0 | 10 | 0.8185 | 0.1815 | 0.0000 | vfxgraph_Earthbender_v1 |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 0.7 | 0.3 | 10 | 0.6989 | 0.3011 | 0.0000 | vfxgraph_Earthbender_v1 |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 0.5 | 0.5 | 10 | 0.6342 | 0.3658 | 0.0000 | FX_LightPillar |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 0.3 | 0.7 | 10 | 0.6263 | 0.3737 | 0.0000 | FX_LightPillar |
| detailed | An earth attack where a brown rock pillar erupts from the ground with dust and debris. | 0.0 | 1.0 | 10 | 0.6319 | 0.3681 | 0.0000 | FX_Weapon Effect |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 1.0 | 0.0 | 10 | 0.8484 | 0.1516 | 0.0000 | vfx_StylizedOrb_v2_Pink |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 0.7 | 0.3 | 10 | 0.7213 | 0.2787 | 0.0000 | FX_Fireball |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 0.5 | 0.5 | 10 | 0.6684 | 0.3316 | 0.0000 | FX_Fireball |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 0.3 | 0.7 | 10 | 0.6155 | 0.3845 | 0.0000 | FX_Fireball |
| detailed | A pink orb with a swirling aura and dark fragments used as a dark magic projectile. | 0.0 | 1.0 | 10 | 0.5662 | 0.4338 | 0.0000 | FX_PinkCross_Up |

## Suggestions
- Consider replacing hashed query embeddings with model-based semantic embeddings for stronger semantic ranking quality.
- Consider caching text-to-K translation results per query during benchmarking to reduce API cost and improve reproducibility.
- Some Google API calls may fail intermittently (5xx/connection reset); adding exponential backoff can reduce fallback frequency.

## Questions
- Do you want me to add real query-text embeddings so wS reflects semantic similarity instead of a constant baseline?
- For future evaluation, should we score against expected target effect IDs (ground truth) instead of only using top1 distance?

## VFX S and K Descriptions

Generated from Search BE/benchmark_artifacts/database.converted.full.json

### FX_Fireball
- S: FX Fireball. * Input: 4 frames of a Unity VFX. * Hint: `FX_Fireball`. * Task: Describe appearance, motion, and likely game usage. * Constraints: Exactly 1-2 concise sentences. No markdown. No bullet points. * Appearance: A dark, spherical object with glowing red/orange lava-like veins. It has a bright core and emits...
- K: duration=1.00s; components=11; shapes=circle, cylinder, sphere; tags: type=[aura, projectile]; element=[fire, shadow, arcane]; motion=[static, trail, swirl, burst, expand, it]; shape=[circle, sphere, cylinder]; color=[red, orange]; speed=[medium, fast]

### FX_Green_Hit
- S: FX Green Hit. * Input: 4 frames of a Unity VFX effect. * Hint: `FX_Green_Hit`. * Requirement: 1-2 concise sentences. * Content: Appearance, motion, likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: A bright green burst of light with radial spikes/streaks and some softer glowy bits. * Frame ...
- K: duration=1.00s; components=5; shapes=circle; tags: type=[explosion]; element=[electric, poison, holy]; motion=[trail, expand, static, instantaneous]; shape=[circle]; color=[red, yellow, green]; speed=[medium, fast]

### FX_Greenlight_shrink
- S: FX Greenlight shrink. * Input: 4 frames of a Unity VFX. * Hint: `FX_Greenlight_shrink`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Frame 1: A faint, greenish-white glowing sphere/ring with some lens flare/...
- K: duration=1.00s; components=8; shapes=circle, cylinder; tags: type=[aura, explosion]; element=[earth, electric, holy, arcane]; motion=[trail, expand, burst, swirl, static, a]; shape=[circle, cylinder, sphere]; color=[red, yellow, green, white]; speed=[medium, fast]

### FX_LightPillar
- S: FX LightPillar. * Input: Four frames of a Unity VFX effect. * Effect Name Hint: `FX_LightPillar`. * Requirement: 1-2 concise sentences. * Content: Describe appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: A bright, vertical pillar of golden/white light erupting from...
- K: duration=1.00s; components=9; shapes=circle, cylinder, sphere; tags: type=[explosion, beam, aura]; element=[holy]; motion=[trail, expand, swirl, static, burst, rapid]; shape=[circle, sphere, cylinder]; color=[red, orange, yellow, white]; speed=[medium, fast, slow]

### FX_LootDrop_Blue
- S: FX LootDrop Blue. VFX FX_LootDrop_Blue captured from gameplay-like frames.
- K: duration=1.00s; components=11; shapes=circle, cylinder, sphere; tags: type=[generic]; motion=[trail, static, swirl, pulse]; shape=[circle, cylinder, sphere]; color=[red, green, blue, cyan]; speed=[medium]

### FX_Magic Door_Gold
- S: FX Magic Door Gold. VFX FX_Magic Door_Gold captured from gameplay-like frames.
- K: duration=1.00s; components=6; shapes=circle, cylinder; tags: type=[aura]; element=[earth, electric, holy, arcane]; motion=[static, trail, swirl]; shape=[circle, cylinder]; color=[red, orange, yellow, blue]; speed=[medium]

### FX_Orange_Slash_1
- S: FX Orange Slash 1. VFX FX_Orange_Slash_1 captured from gameplay-like frames.
- K: duration=1.00s; components=6; shapes=circle, sphere; tags: type=[generic]; motion=[burst, trail, expand, swirl, static]; shape=[sphere, circle]; color=[red, orange]; speed=[medium]

### FX_PinkCross_Up
- S: FX PinkCross Up. * Input: 4 frames of a Unity VFX. * Effect name hint: `FX_PinkCross_Up`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Frame 1: A pinkish-purple glow on the ground with vertical streaks/beams...
- K: duration=1.00s; components=8; shapes=circle, cylinder, sphere; tags: type=[beam, aura]; element=[holy, arcane]; motion=[trail, expand, burst, swirl, static, rising]; shape=[circle, sphere, cylinder]; color=[red, purple, blue, pink]; speed=[medium, fast]

### FX_Purple_Hit_02
- S: FX Purple Hit 02. VFX FX_Purple_Hit_02 captured from gameplay-like frames.
- K: duration=1.00s; components=9; shapes=circle, cylinder, sphere; tags: type=[explosion, beam]; motion=[burst, trail, expand, swirl, static]; shape=[sphere, cylinder, circle]; color=[red, purple, cyan, blue]; speed=[medium]

### FX_Weapon Effect
- S: FX Weapon Effect. VFX FX_Weapon Effect captured from gameplay-like frames.
- K: duration=1.00s; components=8; shapes=circle, cylinder, sphere; tags: type=[generic]; element=[earth]; motion=[trail, expand, static, burst]; shape=[circle, sphere, cylinder]; color=[red, orange]; speed=[medium]

### Shield01_Blue
- S: Shield01 Blue. * Input: 4 frames of a Unity VFX. * Hint: `Shield01_Blue`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Appearance: A blue, spherical energy shield with a hexagonal grid pattern. It has a glow...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[aura, shield]; element=[ice, holy]; motion=[static, the, expand, pulse]; shape=[sphere, circle, cylinder]; color=[red, blue]; speed=[medium, fast]

### vfx_ArcanePortal_v11_Yellow
- S: vfx ArcanePortal v11 Yellow. * Input: 4 frames of a Unity VFX. * Hint: `vfx_ArcanePortal_v11_Yellow`. * Task: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Appearance: Yellow and black colors. Vertical, wavy, glowing...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion, beam, aura]; element=[arcane]; motion=[static, the, swirl]; shape=[sphere, circle, cylinder]; color=[red, yellow, white, black]; speed=[medium]

### vfx_ElectricityDirectional_v2_01
- S: vfx ElectricityDirectional v2 01. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_ElectricityDirectional_v2_01`. * Requirement: 1-2 concise sentences. * Content: Appearance, motion, likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: A bright yellow/white central flash with blue/wh...
- K: duration=1.00s; components=2; shapes=circle; tags: type=[explosion, projectile, aura]; element=[holy, electric]; motion=[trail, expand, burst, rapid]; shape=[circle, cylinder]; color=[cyan, yellow, blue, white]; speed=[medium, fast]

### vfx_FireAttack_lite_v1_orange
- S: vfx FireAttack lite v1 orange. * Input: 4 frames of a Unity VFX. * Effect Name Hint: `vfx_FireAttack_lite_v1_orange`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Frame 1: Orange/yellow glowing swirls on the...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion]; element=[fire, holy]; motion=[static, radial, swirl, expand]; shape=[sphere]; color=[red, orange, yellow]; speed=[medium]

### vfx_FireTornadoTest_v1
- S: vfx FireTornadoTest v1. * Input: 4 frames of a Unity VFX. * Hint: `vfx_FireTornadoTest_v1`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points. * Appearance: Stylized, cel-shaded/anime look. Colors are bright orange, yellow, and black. It'...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[aura]; element=[fire]; motion=[static, spiraling, swirl, trail]; shape=[sphere, circle, cylinder]; color=[red, orange, yellow, black]; speed=[medium, fast]

### vfx_GroundSlash_v1_green
- S: vfx GroundSlash v1 green. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_GroundSlash_v1_green`. * Goal: 1-2 concise sentences describing appearance, motion, and likely game usage. * Constraints: No markdown, no bullet points, exactly 1-2 sentences. * Frame 1: A vertical, bright green glowing line/blade w...
- K: duration=1.00s; components=1; shapes=circle; tags: type=[aura]; element=[holy, poison]; motion=[static, rapidly, expand]; shape=[circle, cylinder]; color=[green]; speed=[medium, fast]

### vfx_Hit_v2
- S: vfx Hit v2. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_Hit_v2`. * Task: Describe appearance, motion, and likely game usage. * Constraints: Exactly 1-2 concise sentences. No markdown. No bullet points. * Frame 1: A bright, glowing purple/pink sphere with a swirling white center. * Frame 2: The effect ...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion, aura]; motion=[static, rapid, swirl, expand]; shape=[sphere, circle]; color=[red, purple, pink, white]; speed=[medium, fast]

### vfx_IceAttack01_v1
- S: vfx IceAttack01 v1. * Input: Four frames of a Unity VFX. * Effect name hint: `vfx_IceAttack01_v1`. * Requirement: 1-2 concise sentences. * Content: Appearance, motion, likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: Blue ice spikes erupting from the ground, surrounded by a white/blue glow...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion]; element=[ice]; motion=[static, the, expand]; shape=[sphere, cylinder]; color=[red, cyan, blue, white]; speed=[medium]

### vfx_StylizedBeam_v2
- S: vfx StylizedBeam v2. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_StylizedBeam_v2`. * Requirement: 1-2 concise sentences. * Content: Appearance, motion, likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: A bright blue glowing sphere with a small, jagged blue line extending upwa...
- K: duration=1.00s; components=5; shapes=circle; tags: type=[explosion, beam, projectile]; element=[holy, arcane]; motion=[static, trail, expand, burst, rapid]; shape=[circle, sphere, cylinder]; color=[blue, cyan, green]; speed=[medium, fast]

### vfx_StylizedOrb_v2_Pink
- S: vfx StylizedOrb v2 Pink. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_StylizedOrb_v2_Pink`. * Goal: Describe appearance, motion, and likely game usage. * Constraints: Exactly 1-2 concise sentences. No markdown. No bullet points. * Appearance: A glowing white/pink core surrounded by a swirling pink nebu...
- K: duration=1.00s; components=1; shapes=circle; tags: type=[explosion, projectile, aura]; element=[holy, shadow, arcane]; motion=[static, the, swirl]; shape=[circle, sphere]; color=[pink, white]; speed=[medium]

### vfx_Water_Burst_v1
- S: vfx Water Burst v1. * Input: 4 frames of a Unity VFX. * Effect name hint: `vfx_Water_Burst_v1`. * Task: Describe appearance, motion, and likely game usage. * Constraints: Exactly 1-2 concise sentences. No markdown. No bullet points. * Frame 1: Small cluster of blue droplets/streaks in the center. * Frame 2: Almost e...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion, aura]; element=[water]; motion=[static, rapid, expand, trail]; shape=[sphere, circle]; color=[red, blue]; speed=[medium, fast]

### vfxgraph_Earthbender_v1
- S: vfxgraph Earthbender v1. * Input: 4 frames of a Unity VFX effect. * Hint: `vfxgraph_Earthbender_v1`. * Requirement: 1-2 concise sentences. * Content: Appearance, motion, likely game usage. * Constraints: No markdown, no bullet points. * Frame 1: A brown rock pillar erupts from the ground, surrounded by white dust/sm...
- K: duration=1.00s; components=1; shapes=sphere; tags: type=[explosion, beam, aura]; element=[earth]; motion=[static, vertical]; shape=[sphere, circle, cylinder]; color=[red, white]; speed=[medium]
