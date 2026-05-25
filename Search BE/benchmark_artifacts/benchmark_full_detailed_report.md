# Full Benchmark Report: VFX Search S/K Weighting

Generated from `Search BE/benchmark_artifacts`. This report is designed to be shared with reviewers before running the opinion survey.

## Executive Summary

- Dataset integrity is structurally clean: 44 MultiK files, 44 frame folders, 44 generated effects, 44 Qwen re-embedded effects, and no malformed K/schema/embedding issues in the audited database.
- Semantic retrieval is currently the strongest signal. On the repeated Full44 benchmark, Qwen S-only reaches `Strict@1=0.9545` and `Strict@3=1.0000`.
- Adding a small amount of K can remain acceptable with online query-K generation: Google `gemma-4-31b-it` at `wS=0.7,wK=0.3` reaches `Strict@1=0.9091`, `Strict@3=0.9773`.
- K-heavy retrieval still degrades sharply. With Google query K, `wS=0,wK=1` only reaches `Strict@1=0.1364`, `Strict@3=0.2500`.
- The oracle K check proves the stored database K can work: each effect's own database K retrieves itself with `Strict@1/@3/@5=1.0000`. The weak point is text-query-K alignment, not broken stored K.
- Current database S descriptions were generated earlier with local Ollama `gemma4:e4b`; the latest query-K benchmark used online Google `gemma-4-31b-it` from `.env`. A strict same-model workflow should regenerate S with the online model before final paper-quality numbers.

## Workflow Audited

1. Raw Unity data: MultiK JSON plus 320 rendered frames per effect, 44 effects total.
2. S generation: local Gemma workflow generated natural-language descriptions from 40 x 8 full-frame contact-sheet views.
3. S embedding: Qwen3 Embedding 4B via local Ollama generated 2560-dimensional S embeddings.
4. K database: Unity MultiK was converted into normalized K with duration, components, HSVA color trails, count curves, roles, shapes, and inferred tags.
5. Query K tests: heuristic query K, local Ollama attempts, online Google `gemma-4-31b-it` query K, and oracle database-K query.
6. Search scoring: final distance is normalized `wS * semantic_distance + wK * kinematic_distance`; lower distance ranks first.

## Dataset Audit Summary

| Check | Value |
| --- | --- |
| Raw MultiK files | 44 |
| Frame folders | 44 |
| Per-effect JSON files | 44 |
| Contact-sheet folders | 44 |
| Normal database effects | 44 |
| Qwen database effects | 44 |
| Normal embedding lengths | {'2048': 44} |
| Qwen embedding lengths | {'2560': 44} |
| Raw component count distribution | {'11': 2, '5': 2, '8': 3, '9': 2, '6': 2, '3': 3, '1': 19, '2': 10, '10': 1} |
| Raw component frame count distribution | {'40': 144} |

Structural audit result: PASS. No ID mismatches, bad frame/contact-sheet counts, malformed K schemas, empty generated fields, or bad embedding vectors were found.

Semantic review flags from the audit, for manual review:
- `FX_Orange_Slash_1`: `id_color_vs_visual_palette`. Description: FX Orange Slash 1. The effect rapidly initiates with three glowing red/orange arcs, which quickly resolves into a sustained, bright cyan horizontal line. This combination of a directional burst followed by a persistent glowing line suggests a powerful slash or energy beam, ideal for visualizing melee combat attacks or targeted abilities.
- `FX_Weapon Effect`: `ambiguous_multi_effect_description`. Description: FX Weapon Effect. This VFX sequence showcases two distinct energy attacks: a fiery, upward-shooting burst of orange and red flames, and a uniform, bright blue light flash. The effects are suitable for high-impact weapon strikes, such as a powerful magic blast or a charged energy discharge.
- `vfx_MagicOrb02_Tut`: `description_color_vs_visual_palette`. Description: vfx MagicOrb02 Tut. A glowing, ethereal orb of fine orange and gold particles pulses gently within a semi-translucent, spherical structure. It appears to charge up slowly before diffusing, making it suitable for magic spell casting, healing buffs, or mysterious resource collection pickups.

## Metric Definitions

- `Strict@1`: expected exact target is ranked first.
- `Strict@3`: expected exact target appears within top 3.
- `Strict MRR@5`: reciprocal rank of exact target inside top 5, averaged across queries.
- `Relaxed@k`: same as strict, but accepts a small manually defined set of similar targets for Query10 suites. For Full44-by-ID, strict and relaxed are identical.
- `Avg Dist`: mean top-1 distance. Lower is better.
- `Avg Score`: `1 - Avg Dist`. Higher is better.

## Main Full44 Results

### A. Qwen S Embedding + Heuristic Query K, 20 Repeats

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0000 | 0.0000 | 880 | 0.8796 | 0.1204 | 0.9545 | 1.0000 | 0.9773 | 0.9545 | 1.0000 | 0.9773 |
| 0.7000 | 0.3000 | 880 | 0.7928 | 0.2072 | 0.8636 | 1.0000 | 0.9318 | 0.8636 | 1.0000 | 0.9318 |
| 0.5000 | 0.5000 | 880 | 0.7432 | 0.2568 | 0.5682 | 0.8182 | 0.6996 | 0.5682 | 0.8182 | 0.6996 |
| 0.3000 | 0.7000 | 880 | 0.7032 | 0.2968 | 0.3182 | 0.5909 | 0.4879 | 0.3182 | 0.5909 | 0.4879 |
| 0.0000 | 1.0000 | 880 | 0.6585 | 0.3415 | 0.0909 | 0.2045 | 0.1625 | 0.0909 | 0.2045 | 0.1625 |

### B. Qwen S Embedding + Google `gemma-4-31b-it` Query K, 1 Repeat

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0000 | 0.0000 | 44 | 0.8792 | 0.1208 | 0.9318 | 1.0000 | 0.9659 | 0.9318 | 1.0000 | 0.9659 |
| 0.7000 | 0.3000 | 44 | 0.7474 | 0.2526 | 0.9091 | 0.9773 | 0.9489 | 0.9091 | 0.9773 | 0.9489 |
| 0.5000 | 0.5000 | 44 | 0.6728 | 0.3272 | 0.5000 | 0.7727 | 0.6576 | 0.5000 | 0.7727 | 0.6576 |
| 0.3000 | 0.7000 | 44 | 0.6160 | 0.3840 | 0.2727 | 0.4091 | 0.3417 | 0.2727 | 0.4091 | 0.3417 |
| 0.0000 | 1.0000 | 44 | 0.5486 | 0.4514 | 0.1364 | 0.2500 | 0.1875 | 0.1364 | 0.2500 | 0.1875 |

This run used `.env` provider/model, `query_k_mode=llm`, and `--llm-rate-limit-per-minute 15`. The cache contains all 44 query-K entries and no empty components.

### C. Oracle Database-K Check

| Check | Value |
| --- | --- |
| Count | 44 |
| Strict@1 | 1.0000 |
| Strict@3 | 1.0000 |
| Strict@5 | 1.0000 |
| Non-top1 cases | 0 |

Oracle K validates the stored K representation and distance function for exact K-to-K matching. It does not validate text-to-K translation quality.

## Query10 Benchmark Results

### Baseline-10

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0000 | 0.0000 | 100 | 0.8603 | 0.1397 | 0.8000 | 0.9000 | 0.8700 | 0.8000 | 1.0000 | 0.8833 |
| 0.7000 | 0.3000 | 100 | 0.7891 | 0.2109 | 0.7000 | 0.9000 | 0.8083 | 0.7000 | 0.9000 | 0.8083 |
| 0.5000 | 0.5000 | 100 | 0.7442 | 0.2558 | 0.7000 | 0.9000 | 0.8250 | 0.7000 | 0.9000 | 0.8250 |
| 0.3000 | 0.7000 | 100 | 0.7007 | 0.2993 | 0.6000 | 0.9000 | 0.7500 | 0.7000 | 0.9000 | 0.8000 |
| 0.0000 | 1.0000 | 100 | 0.6482 | 0.3518 | 0.2000 | 0.5000 | 0.3667 | 0.4000 | 0.7000 | 0.5167 |

### Extended-10

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0000 | 0.0000 | 100 | 0.8739 | 0.1261 | 0.9000 | 1.0000 | 0.9500 | 1.0000 | 1.0000 | 1.0000 |
| 0.7000 | 0.3000 | 100 | 0.7801 | 0.2199 | 0.8000 | 1.0000 | 0.8833 | 0.9000 | 1.0000 | 0.9500 |
| 0.5000 | 0.5000 | 100 | 0.7281 | 0.2719 | 0.4000 | 0.8000 | 0.5867 | 0.5000 | 0.8000 | 0.6533 |
| 0.3000 | 0.7000 | 100 | 0.6858 | 0.3142 | 0.2000 | 0.4000 | 0.3450 | 0.2000 | 0.5000 | 0.3950 |
| 0.0000 | 1.0000 | 100 | 0.6399 | 0.3601 | 0.0000 | 0.0000 | 0.0450 | 0.0000 | 0.0000 | 0.0450 |

### Noisy-10

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0000 | 0.0000 | 100 | 0.8516 | 0.1484 | 0.6000 | 0.7000 | 0.6750 | 0.8000 | 0.9000 | 0.8500 |
| 0.7000 | 0.3000 | 100 | 0.7808 | 0.2192 | 0.6000 | 0.7000 | 0.6583 | 0.7000 | 0.9000 | 0.8000 |
| 0.5000 | 0.5000 | 100 | 0.7416 | 0.2584 | 0.4000 | 0.6000 | 0.4917 | 0.5000 | 0.8000 | 0.6417 |
| 0.3000 | 0.7000 | 100 | 0.7073 | 0.2927 | 0.4000 | 0.4000 | 0.4200 | 0.5000 | 0.5000 | 0.5450 |
| 0.0000 | 1.0000 | 100 | 0.6677 | 0.3323 | 0.2000 | 0.3000 | 0.2333 | 0.2000 | 0.4000 | 0.2667 |

## Failure Pattern Analysis

K-heavy ranking tends to collapse toward a small set of broad K-neighbors rather than the intended effect. This suggests query K is too generic or structurally mismatched against multi-component database K.

Examples where Google query K at `wS=0,wK=1` misses top-1:

| Query | Target | Target rank | Top1 | Top5 |
| --- | --- | --- | --- | --- |
| fx green hit | FX_Green_Hit | 2 | vfx_Fire02_v2 | vfx_Fire02_v2, FX_Green_Hit, vfx_Electricity_Burst_v2, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue |
| fx greenlight shrink | FX_Greenlight_shrink | not in top5 | vfx_Fire02_v2 | vfx_Fire02_v2, vfx_DarkOil_Burst_v1, FX_Magic Door_Gold, vfx_Slash_v2_03, vfx_FireAttack_v3_green |
| fx light pillar | FX_LightPillar | 3 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, vfx_SwordVFX_v4, FX_LightPillar, FX_Magic Door_Gold, vfx_LootDrop01_lvl1 |
| fx pink cross up | FX_PinkCross_Up | 4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Orange_Slash_1, FX_LootDrop_Blue, FX_PinkCross_Up, FX_Green_Hit |
| fx purple hit 02 | FX_Purple_Hit_02 | 2 | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue, FX_Weapon Effect |
| fx weapon effect | FX_Weapon Effect | not in top5 | FX_Green_Hit | FX_Green_Hit, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue, FX_Purple_Hit_02, FX_LightPillar |
| shield01 orange | Shield01_Orange | not in top5 | vfx_FireAttack_v3_green | vfx_FireAttack_v3_green, FX_Fireball, vfx_IceAttack03_v2_orange, FX_Weapon Effect, vfx_KassSlash_v0_lite |
| vfx arcane portal v1 purple | vfx_ArcanePortal_v1_purple | not in top5 | FX_Magic Door_Gold | FX_Magic Door_Gold, FX_Fireball, FX_LootDrop_Blue, vfx_ArcaneTornado_v1, FX_Purple_Hit_02 |
| vfx arcane tornado v1 | vfx_ArcaneTornado_v1 | 3 | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Purple_Hit_02, vfx_ArcaneTornado_v1, FX_Fireball, vfx_LootDrop04_lvl4 |
| vfx dark oil burst v1 | vfx_DarkOil_Burst_v1 | not in top5 | FX_Green_Hit | FX_Green_Hit, FX_Weapon Effect, FX_LightPillar, FX_Orange_Slash_1, FX_LootDrop_Blue |
| vfx electric arc v1 | vfx_ElectricArc_v1 | not in top5 | FX_Orange_Slash_1 | FX_Orange_Slash_1, FX_Green_Hit, FX_LootDrop_Blue, FX_LightPillar, FX_Purple_Hit_02 |
| vfx electricity burst v2 | vfx_Electricity_Burst_v2 | not in top5 | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, FX_LootDrop_Blue, vfx_SC_Trail_Purple_v1, FX_LightPillar |
| vfx fire02 v2 | vfx_Fire02_v2 | not in top5 | FX_Fireball | FX_Fireball, FX_Magic Door_Gold, FX_Purple_Hit_02, FX_Weapon Effect, FX_Greenlight_shrink |
| vfx fire attack v3 green | vfx_FireAttack_v3_green | not in top5 | FX_Fireball | FX_Fireball, FX_Orange_Slash_1, FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Greenlight_shrink |
| vfx ground slash v1 green | vfx_GroundSlash_v1_green | not in top5 | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, FX_LootDrop_Blue, vfx_SC_Trail_Purple_v1, FX_Greenlight_shrink |
| vfx hit v14 | vfx_Hit_v14 | not in top5 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Green_Hit, Shield01_Orange, FX_Magic Door_Gold, FX_Weapon Effect |

Examples where Google mixed weighting `wS=0.7,wK=0.3` misses top-1:

| Query | Target | Target rank | Top1 | Top5 |
| --- | --- | --- | --- | --- |
| vfx level up v2 blue | vfx_LevelUp_v2_blue | 2 | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LevelUp_v2_blue, vfx_ArcaneTornado_v1, vfx_LootDrop04_lvl4, FX_Weapon Effect |
| vfx loot drop01 lvl1 | vfx_LootDrop01_lvl1 | 2 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, vfx_LootDrop01_lvl1, FX_LootDrop_Blue, vfx_LootDrop03_lvl3, vfx_LootDrop04_lvl4 |
| vfx loot drop02 lvl2 | vfx_LootDrop02_lvl2 | 4 | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop02_lvl2, vfx_LootDrop04_lvl4 |
| vfx slash v2 03 | vfx_Slash_v2_03 | 2 | vfx_SwordVFX_v4 | vfx_SwordVFX_v4, vfx_Slash_v2_03, vfx_KassSlash_v0_lite, FX_Orange_Slash_1, vfx_GroundSlash_v1_green |

## Interpretation

The strongest current production-like setting is S-dominant. Online LLM query K is qualitatively richer than heuristic K, but it is not aligned enough for high K weights.

Likely causes:

- Full44 queries are short ID-derived phrases and often omit visual details needed for component count, temporal curves, or multi-role structure.
- Query K is generated as an imagined VFX schema, while database K is measured Unity telemetry. These are related but not calibrated to the same distribution.
- The K distance gives meaningful weight to component count, role, shape, trail, color, temporal curves, duration, and tags. Poor guesses can overpower semantic embeddings.
- The database descriptions and query-K model are not yet same-model.

## Recommendations

1. Keep `wS` dominant for current demos and user testing: `wS=1.0,wK=0.0` or at most `wS=0.7,wK=0.3`.
2. Do not use K-only ranking as a primary benchmark claim yet. Use oracle K only as a diagnostic.
3. Regenerate S descriptions with the same online model used for query K if a strict same-model workflow is needed.
4. Add query-K calibration: generate query K from richer prompts, or map text into K tags only before full component/trail matching.
5. Consider semantic top-N retrieval followed by K reranking inside that candidate set.
6. Run the included survey HTML to collect subjective judgments of visual relevance.

## Opinion Survey Artifact

- HTML survey: `benchmark_opinion_survey.html`
- Hostable static survey folder: `benchmark_opinion_survey_site/`
- Survey case JSON: `benchmark_opinion_survey_cases.json`

The survey presents each Full44 query with a looping View 2 / 45-degree GIF, the target description, and three system result lists: S-only, S70/K30, and K-only. Reviewers can select any useful result inside each top-5 list, then give each retrieval setting a 1-to-5 overall score before submitting responses to the survey database.

## Reproducibility Notes

- Google AI Studio rate limit used: 15 calls/minute.
- Query-K model for completed online run: `google_ai_studio / gemma-4-31b-it`.
- Local Ollama text-generation models could not run reliably for query-K generation because of memory/model-load errors; those local LLM-K runs fell back to heuristic K and should not be treated as true LLM-K evidence.
- Qwen embedding model: local Ollama `qwen3-embedding:4b`.
- S database source: `database.local_gemma_fullframes.generated.json`.
- Qwen database source: `database.local_gemma_qwen3_embedding_4b.generated.json`.

## Appendix: Full44 Google Query-K Per-Query Result Lists

| Query | Target | S-only top1 | S-only top5 | S70/K30 top1 | S70/K30 top5 | K-only top1 | K-only top5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fx fireball | FX_Fireball | FX_Fireball | FX_Fireball, vfx_Fire02_v2, vfx_FireAttack_v3_green, vfx_IceAttack03_v2_orange, FX_Weapon Effect | FX_Fireball | FX_Fireball, vfx_Fire02_v2, FX_Weapon Effect, vfx_FireAttack_v3_green, vfx_IceAttack03_v2_orange | FX_Fireball | FX_Fireball, FX_Magic Door_Gold, FX_Greenlight_shrink, FX_Orange_Slash_1, FX_Weapon Effect |
| fx green hit | FX_Green_Hit | FX_Green_Hit | FX_Green_Hit, vfx_FireAttack_v3_green, vfx_Fire02_v2, vfx_Hit_v14, vfx_MeteorRain_v4 | FX_Green_Hit | FX_Green_Hit, vfx_Fire02_v2, vfx_LootDrop02_lvl2, FX_Purple_Hit_02, vfx_FireAttack_v3_green | vfx_Fire02_v2 | vfx_Fire02_v2, FX_Green_Hit, vfx_Electricity_Burst_v2, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue |
| fx greenlight shrink | FX_Greenlight_shrink | FX_Greenlight_shrink | FX_Greenlight_shrink, vfx_LootDrop02_lvl2, vfx_Fire02_v2, vfx_FireAttack_v3_green, vfx_LevelUp_v2_blue | FX_Greenlight_shrink | FX_Greenlight_shrink, vfx_Fire02_v2, vfx_LootDrop02_lvl2, vfx_FireAttack_v3_green, vfx_MagicOrb02_Tut | vfx_Fire02_v2 | vfx_Fire02_v2, vfx_DarkOil_Burst_v1, FX_Magic Door_Gold, vfx_Slash_v2_03, vfx_FireAttack_v3_green |
| fx light pillar | FX_LightPillar | FX_LightPillar | FX_LightPillar, vfx_MagicOrb02_Tut, vfxgraph_StylizedSmoke_v1.6, vfx_LevelUp_v2_blue, vfx_FireAttack_v3_green | FX_LightPillar | FX_LightPillar, vfx_LootDrop05_lvl5, vfx_SwordVFX_v4, vfx_ElectricArc_v1, vfx_Fire02_v2 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, vfx_SwordVFX_v4, FX_LightPillar, FX_Magic Door_Gold, vfx_LootDrop01_lvl1 |
| fx loot drop blue | FX_LootDrop_Blue | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop03_lvl3, vfx_LootDrop02_lvl2, vfx_LootDrop05_lvl5 | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LootDrop03_lvl3, vfx_LootDrop01_lvl1, vfx_LootDrop04_lvl4, vfx_LootDrop02_lvl2 | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Purple_Hit_02, FX_Green_Hit, FX_Weapon Effect, FX_LightPillar |
| fx magic door gold | FX_Magic Door_Gold | FX_Magic Door_Gold | FX_Magic Door_Gold, vfx_Portal_v6, vfx_MagicOrb02_Tut, vfx_ArcanePortal_v1_purple, vfx_LootDrop05_lvl5 | FX_Magic Door_Gold | FX_Magic Door_Gold, vfx_ArcaneTornado_v1, FX_Weapon Effect, vfx_LootDrop05_lvl5, vfx_Portal_v6 | FX_Magic Door_Gold | FX_Magic Door_Gold, FX_Fireball, vfx_ArcaneTornado_v1, FX_Weapon Effect, FX_Greenlight_shrink |
| fx orange slash 1 | FX_Orange_Slash_1 | FX_Orange_Slash_1 | FX_Orange_Slash_1, vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4, vfx_IceAttack03_v2_orange | FX_Orange_Slash_1 | FX_Orange_Slash_1, vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4, vfx_GroundSlash_v1_green | FX_Orange_Slash_1 | FX_Orange_Slash_1, FX_Fireball, vfx_SC_Trail_Purple_v1, FX_Purple_Hit_02, vfx_LootDrop01_lvl1 |
| fx pink cross up | FX_PinkCross_Up | FX_PinkCross_Up | FX_PinkCross_Up, vfx_LevelUp_v2_blue, vfx_MagicOrb02_Tut, vfx_Fire02_v2, vfxgraph_StylizedSmoke_v1.6 | FX_PinkCross_Up | FX_PinkCross_Up, FX_Purple_Hit_02, FX_Weapon Effect, vfx_ArcaneTornado_v1, vfx_SwordVFX_v4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Orange_Slash_1, FX_LootDrop_Blue, FX_PinkCross_Up, FX_Green_Hit |
| fx purple hit 02 | FX_Purple_Hit_02 | FX_Purple_Hit_02 | FX_Purple_Hit_02, vfx_Hit_v14, vfx_Fire02_v2, vfx_LevelUp_v2_blue, vfx_MeteorRain_v4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Weapon Effect, vfx_SC_Trail_Purple_v1, FX_Green_Hit, vfx_Fire02_v2 | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue, FX_Weapon Effect |
| fx weapon effect | FX_Weapon Effect | FX_Weapon Effect | FX_Weapon Effect, vfx_SwordVFX_v4, vfx_KassSlash_v0_lite, vfx_FireAttack_v3_green, vfx_Fire02_v2 | FX_Weapon Effect | FX_Weapon Effect, vfx_SwordVFX_v4, vfx_SC_Trail_Purple_v1, FX_Green_Hit, vfx_Fire02_v2 | FX_Green_Hit | FX_Green_Hit, vfx_SC_Trail_Purple_v1, FX_LootDrop_Blue, FX_Purple_Hit_02, FX_LightPillar |
| shield01 orange | Shield01_Orange | Shield01_Orange | Shield01_Orange, vfx_MagicOrb02_Tut, vfx_IceAttack03_v2_orange, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_OrbExplosion_v1_orange | Shield01_Orange | Shield01_Orange, vfx_MagicOrb02_Tut, vfx_IceAttack03_v2_orange, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_FireAttack_v3_green | vfx_FireAttack_v3_green | vfx_FireAttack_v3_green, FX_Fireball, vfx_IceAttack03_v2_orange, FX_Weapon Effect, vfx_KassSlash_v0_lite |
| vfx arcane portal v1 purple | vfx_ArcanePortal_v1_purple | vfx_ArcanePortal_v1_purple | vfx_ArcanePortal_v1_purple, vfx_Portal_v6, vfx_ArcaneTornado_v1, FX_Magic Door_Gold, vfx_MagicOrb02_Tut | vfx_ArcanePortal_v1_purple | vfx_ArcanePortal_v1_purple, vfx_Portal_v6, vfx_ArcaneTornado_v1, FX_Magic Door_Gold, FX_Purple_Hit_02 | FX_Magic Door_Gold | FX_Magic Door_Gold, FX_Fireball, FX_LootDrop_Blue, vfx_ArcaneTornado_v1, FX_Purple_Hit_02 |
| vfx arcane tornado v1 | vfx_ArcaneTornado_v1 | vfx_ArcaneTornado_v1 | vfx_ArcaneTornado_v1, vfx_ElectricArc_v1, vfx_ArcanePortal_v1_purple, vfxgraph_StylizedSmoke_v1.6, vfx_MeteorRain_v4 | vfx_ArcaneTornado_v1 | vfx_ArcaneTornado_v1, vfx_ElectricArc_v1, vfx_ArcanePortal_v1_purple, FX_Magic Door_Gold, FX_Weapon Effect | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Purple_Hit_02, vfx_ArcaneTornado_v1, FX_Fireball, vfx_LootDrop04_lvl4 |
| vfx dark oil burst v1 | vfx_DarkOil_Burst_v1 | vfx_DarkOil_Burst_v1 | vfx_DarkOil_Burst_v1, vfx_Fire02_v2, vfx_IceAttack03_v2_orange, vfxgraph_StylizedSmoke_v1.6, vfx_Electricity_Burst_v2 | vfx_DarkOil_Burst_v1 | vfx_DarkOil_Burst_v1, vfx_Fire02_v2, vfx_Electricity_Burst_v2, FX_Weapon Effect, vfx_SwordVFX_v4 | FX_Green_Hit | FX_Green_Hit, FX_Weapon Effect, FX_LightPillar, FX_Orange_Slash_1, FX_LootDrop_Blue |
| vfx electric arc v1 | vfx_ElectricArc_v1 | vfx_ElectricArc_v1 | vfx_ElectricArc_v1, vfx_Electricity_Burst_v2, vfx_FireAttack_v3_green, vfx_SwordVFX_v4, vfxgraph_LightningStrike07_blue | vfx_ElectricArc_v1 | vfx_ElectricArc_v1, vfx_Electricity_Burst_v2, vfx_SwordVFX_v4, FX_Orange_Slash_1, vfx_ArcaneTornado_v1 | FX_Orange_Slash_1 | FX_Orange_Slash_1, FX_Green_Hit, FX_LootDrop_Blue, FX_LightPillar, FX_Purple_Hit_02 |
| vfx electricity burst v2 | vfx_Electricity_Burst_v2 | vfx_Electricity_Burst_v2 | vfx_Electricity_Burst_v2, vfx_ElectricArc_v1, vfx_Fire02_v2, vfxgraph_LightningStrike07_blue, vfx_IceAttack03_v2_orange | vfx_Electricity_Burst_v2 | vfx_Electricity_Burst_v2, vfx_ElectricArc_v1, vfx_Fire02_v2, FX_Purple_Hit_02, FX_Weapon Effect | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, FX_LootDrop_Blue, vfx_SC_Trail_Purple_v1, FX_LightPillar |
| vfx fire02 v2 | vfx_Fire02_v2 | vfx_Fire02_v2 | vfx_Fire02_v2, vfx_FireAttack_v3_green, vfx_IceAttack03_v2_orange, vfxgraph_StylizedSmoke_v1.6, FX_Weapon Effect | vfx_Fire02_v2 | vfx_Fire02_v2, FX_Weapon Effect, FX_Fireball, vfx_IceAttack03_v2_orange, vfx_FireAttack_v3_green | FX_Fireball | FX_Fireball, FX_Magic Door_Gold, FX_Purple_Hit_02, FX_Weapon Effect, FX_Greenlight_shrink |
| vfx fire attack v3 green | vfx_FireAttack_v3_green | vfx_FireAttack_v3_green | vfx_FireAttack_v3_green, vfx_Fire02_v2, vfx_IceAttack03_v2_orange, vfx_MeteorRain_v4, FX_Weapon Effect | vfx_FireAttack_v3_green | vfx_FireAttack_v3_green, vfx_Fire02_v2, vfx_GroundSlash_v1_green, FX_Weapon Effect, vfx_IceAttack03_v2_orange | FX_Fireball | FX_Fireball, FX_Orange_Slash_1, FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Greenlight_shrink |
| vfx ground slash v1 green | vfx_GroundSlash_v1_green | vfx_GroundSlash_v1_green | vfx_GroundSlash_v1_green, vfx_KassSlash_v0_lite, vfx_Slash_v2_03, FX_Orange_Slash_1, vfx_FireAttack_v3_green | vfx_GroundSlash_v1_green | vfx_GroundSlash_v1_green, FX_Orange_Slash_1, vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4 | FX_Green_Hit | FX_Green_Hit, FX_Purple_Hit_02, FX_LootDrop_Blue, vfx_SC_Trail_Purple_v1, FX_Greenlight_shrink |
| vfx hit v14 | vfx_Hit_v14 | vfx_Hit_v14 | vfx_Hit_v14, vfx_MeteorRain_v4, vfx_SwordVFX_v4, vfx_LevelUp_v2_blue, FX_Weapon Effect | vfx_Hit_v14 | vfx_Hit_v14, FX_Weapon Effect, FX_Purple_Hit_02, vfx_SwordVFX_v4, vfx_SC_Trail_Purple_v1 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Green_Hit, Shield01_Orange, FX_Magic Door_Gold, FX_Weapon Effect |
| vfx ice attack03 v2 orange | vfx_IceAttack03_v2_orange | vfx_IceAttack03_v2_orange | vfx_IceAttack03_v2_orange, vfx_MagicOrb02_Tut, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_Lightning01_Hit_orange, vfx_OrbExplosion_v1_orange | vfx_IceAttack03_v2_orange | vfx_IceAttack03_v2_orange, FX_Orange_Slash_1, vfx_OrbExplosion_v1_orange, vfx_MagicOrb02_Tut, FX_Weapon Effect | FX_Orange_Slash_1 | FX_Orange_Slash_1, FX_Green_Hit, FX_Purple_Hit_02, FX_Fireball, FX_LightPillar |
| vfx kass slash v0 lite | vfx_KassSlash_v0_lite | vfx_KassSlash_v0_lite | vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4, FX_Orange_Slash_1, vfx_GroundSlash_v1_green | vfx_KassSlash_v0_lite | vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4, FX_Orange_Slash_1, vfx_GroundSlash_v1_green | vfx_SC_Trail_Purple_v1 | vfx_SC_Trail_Purple_v1, FX_Purple_Hit_02, FX_Weapon Effect, vfx_ElectricArc_v1, vfx_Electricity_Burst_v2 |
| vfx level up v2 blue | vfx_LevelUp_v2_blue | vfx_LevelUp_v2_blue | vfx_LevelUp_v2_blue, vfx_LootDrop04_lvl4, vfxgraph_StylizedSmoke_v1.6, vfx_MagicOrb02_Tut, FX_LootDrop_Blue | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LevelUp_v2_blue, vfx_ArcaneTornado_v1, vfx_LootDrop04_lvl4, FX_Weapon Effect | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Purple_Hit_02, FX_Green_Hit, FX_Fireball |
| vfx lightning01 hit orange | vfx_Lightning01_Hit_orange | vfx_Lightning01_Hit_orange | vfx_Lightning01_Hit_orange, vfxgraph_LightningStrike07_blue, vfx_IceAttack03_v2_orange, vfx_MagicOrb02_Tut, vfx_Hit_v14 | vfx_Lightning01_Hit_orange | vfx_Lightning01_Hit_orange, FX_Orange_Slash_1, FX_Purple_Hit_02, vfx_Electricity_Burst_v2, FX_Weapon Effect | FX_Green_Hit | FX_Green_Hit, FX_LightPillar, FX_Purple_Hit_02, FX_Orange_Slash_1, vfx_Electricity_Burst_v2 |
| vfx loot drop01 lvl1 | vfx_LootDrop01_lvl1 | vfx_LootDrop01_lvl1 | vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop02_lvl2, vfx_LootDrop04_lvl4, vfx_LootDrop03_lvl3 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, vfx_LootDrop01_lvl1, FX_LootDrop_Blue, vfx_LootDrop03_lvl3, vfx_LootDrop04_lvl4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Magic Door_Gold, FX_Greenlight_shrink, Shield01_Orange, FX_Fireball |
| vfx loot drop02 lvl2 | vfx_LootDrop02_lvl2 | vfx_LootDrop02_lvl2 | vfx_LootDrop02_lvl2, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop04_lvl4, vfx_LootDrop03_lvl3 | FX_LootDrop_Blue | FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop02_lvl2, vfx_LootDrop04_lvl4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Magic Door_Gold, Shield01_Orange, FX_LootDrop_Blue, FX_Green_Hit |
| vfx loot drop03 lvl3 | vfx_LootDrop03_lvl3 | vfx_LootDrop03_lvl3 | vfx_LootDrop03_lvl3, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop04_lvl4, vfx_LootDrop02_lvl2 | vfx_LootDrop03_lvl3 | vfx_LootDrop03_lvl3, FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop04_lvl4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Magic Door_Gold, FX_Fireball, Shield01_Orange, FX_Green_Hit |
| vfx loot drop04 lvl4 | vfx_LootDrop04_lvl4 | vfx_LootDrop04_lvl4 | vfx_LootDrop04_lvl4, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop02_lvl2, vfx_LootDrop03_lvl3 | vfx_LootDrop04_lvl4 | vfx_LootDrop04_lvl4, FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop05_lvl5, vfx_LootDrop03_lvl3 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Green_Hit, FX_LootDrop_Blue, FX_PinkCross_Up, FX_Weapon Effect |
| vfx loot drop05 lvl5 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, vfx_LootDrop01_lvl1, vfx_LootDrop04_lvl4, vfx_LootDrop02_lvl2, vfx_LootDrop03_lvl3 | vfx_LootDrop05_lvl5 | vfx_LootDrop05_lvl5, FX_LootDrop_Blue, vfx_LootDrop01_lvl1, vfx_LootDrop03_lvl3, vfx_LootDrop04_lvl4 | FX_Purple_Hit_02 | FX_Purple_Hit_02, FX_Green_Hit, FX_Magic Door_Gold, Shield01_Orange, FX_Greenlight_shrink |
| vfx magic orb02 tut | vfx_MagicOrb02_Tut | vfx_MagicOrb02_Tut | vfx_MagicOrb02_Tut, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_ArcaneTornado_v1, vfx_OrbExplosion_v1_orange, vfx_Fire02_v2 | vfx_MagicOrb02_Tut | vfx_MagicOrb02_Tut, vfx_ArcaneTornado_v1, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_OrbExplosion_v1_orange, FX_Magic Door_Gold | vfx_ArcaneTornado_v1 | vfx_ArcaneTornado_v1, FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Fireball, vfx_OrbExplosion_v1_orange |
| vfx meteor rain v4 | vfx_MeteorRain_v4 | vfx_MeteorRain_v4 | vfx_MeteorRain_v4, vfx_LootDrop04_lvl4, vfx_SwordVFX_v4, vfx_LevelUp_v2_blue, vfxgraph_StylizedSmoke_v1.6 | vfx_MeteorRain_v4 | vfx_MeteorRain_v4, vfx_SwordVFX_v4, FX_Weapon Effect, vfx_Fire02_v2, vfx_SC_Trail_Purple_v1 | FX_Fireball | FX_Fireball, FX_Orange_Slash_1, FX_Weapon Effect, FX_Magic Door_Gold, FX_Purple_Hit_02 |
| vfx muzzle flash v1 | vfx_MuzzleFlash_v1 | vfx_MuzzleFlash_v1 | vfx_MuzzleFlash_v1, vfx_Fire02_v2, FX_Weapon Effect, vfx_LevelUp_v2_blue, vfxgraph_StylizedSmoke_v1.6 | vfx_MuzzleFlash_v1 | vfx_MuzzleFlash_v1, vfx_Fire02_v2, FX_Weapon Effect, vfx_Electricity_Burst_v2, vfx_SwordVFX_v4 | vfx_Electricity_Burst_v2 | vfx_Electricity_Burst_v2, FX_Purple_Hit_02, FX_Green_Hit, FX_Fireball, vfx_Fire02_v2 |
| vfx orb explosion v1 orange | vfx_OrbExplosion_v1_orange | vfx_MagicOrb02_Tut | vfx_MagicOrb02_Tut, vfx_OrbExplosion_v1_orange, vfx_IceAttack03_v2_orange, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_LootDrop05_lvl5 | vfx_OrbExplosion_v1_orange | vfx_OrbExplosion_v1_orange, vfx_MagicOrb02_Tut, vfx_IceAttack03_v2_orange, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_LootDrop05_lvl5 | FX_Fireball | FX_Fireball, FX_Green_Hit, FX_Purple_Hit_02, FX_Orange_Slash_1, FX_Weapon Effect |
| vfx portal v6 | vfx_Portal_v6 | vfx_Portal_v6 | vfx_Portal_v6, vfx_ArcanePortal_v1_purple, FX_Magic Door_Gold, vfxgraph_StylizedSmoke_v1.6, vfx_LevelUp_v2_blue | vfx_Portal_v6 | vfx_Portal_v6, FX_Magic Door_Gold, vfx_ArcaneTornado_v1, vfx_ArcanePortal_v1_purple, FX_Weapon Effect | FX_Magic Door_Gold | FX_Magic Door_Gold, vfx_ArcaneTornado_v1, FX_LootDrop_Blue, FX_Fireball, FX_Weapon Effect |
| vfx sc trail purple v1 | vfx_SC_Trail_Purple_v1 | vfx_SC_Trail_Purple_v1 | vfx_SC_Trail_Purple_v1, vfx_SwordVFX_v4, vfxgraph_StylizedSmoke_v1.6, vfx_LevelUp_v2_blue, vfx_ArcanePortal_v1_purple | vfx_SC_Trail_Purple_v1 | vfx_SC_Trail_Purple_v1, vfx_ArcanePortal_v1_purple, vfx_SwordVFX_v4, vfx_FireAttack_v3_green, FX_Purple_Hit_02 | vfx_SC_Trail_Purple_v1 | vfx_SC_Trail_Purple_v1, vfx_LootDrop04_lvl4, vfx_ArcanePortal_v1_purple, FX_LootDrop_Blue, vfx_GroundSlash_v1_green |
| vfx sci fi barrier dots v2 | vfx_SciFi_Barrier_Dots_v2 | vfx_SciFi_Barrier_Dots_v2 | vfx_SciFi_Barrier_Dots_v2, vfx_LevelUp_v2_blue, vfxgraph_StylizedSmoke_v1.6, vfx_Fire02_v2, vfx_SwordVFX_v4 | vfx_SciFi_Barrier_Dots_v2 | vfx_SciFi_Barrier_Dots_v2, vfx_Fire02_v2, vfx_SwordVFX_v4, vfx_ElectricArc_v1, FX_LootDrop_Blue | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Magic Door_Gold, vfx_ArcaneTornado_v1, vfx_LootDrop01_lvl1, vfx_ElectricArc_v1 |
| vfx slash v2 03 | vfx_Slash_v2_03 | vfx_KassSlash_v0_lite | vfx_KassSlash_v0_lite, vfx_Slash_v2_03, vfx_SwordVFX_v4, FX_Orange_Slash_1, vfx_GroundSlash_v1_green | vfx_SwordVFX_v4 | vfx_SwordVFX_v4, vfx_Slash_v2_03, vfx_KassSlash_v0_lite, FX_Orange_Slash_1, vfx_GroundSlash_v1_green | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Orange_Slash_1, FX_LightPillar, FX_PinkCross_Up, vfx_SwordVFX_v4 |
| vfx stylized beam simple | vfx_StylizedBeam_simple | vfx_StylizedBeam_simple | vfx_StylizedBeam_simple, vfx_SwordVFX_v4, vfx_KassSlash_v0_lite, vfx_FireAttack_v3_green, vfxgraph_StylizedSmoke_v1.6 | vfx_StylizedBeam_simple | vfx_StylizedBeam_simple, vfx_KassSlash_v0_lite, vfx_SwordVFX_v4, vfx_SciFi_Barrier_Dots_v2, vfx_StylizedOrb_v2_OrangeDarkBlue | vfx_KassSlash_v0_lite | vfx_KassSlash_v0_lite, FX_LootDrop_Blue, vfx_StylizedBeam_simple, vfx_SciFi_Barrier_Dots_v2, vfx_ArcanePortal_v1_purple |
| vfx stylized orb v2 orange dark blue | vfx_StylizedOrb_v2_OrangeDarkBlue | vfx_MagicOrb02_Tut | vfx_MagicOrb02_Tut, vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_OrbExplosion_v1_orange, vfx_IceAttack03_v2_orange, vfx_ArcaneTornado_v1 | vfx_StylizedOrb_v2_OrangeDarkBlue | vfx_StylizedOrb_v2_OrangeDarkBlue, vfx_MagicOrb02_Tut, vfx_OrbExplosion_v1_orange, vfx_ArcaneTornado_v1, FX_Magic Door_Gold | FX_Magic Door_Gold | FX_Magic Door_Gold, FX_LootDrop_Blue, FX_Fireball, FX_Greenlight_shrink, vfx_ArcaneTornado_v1 |
| vfx sword vfx v4 | vfx_SwordVFX_v4 | vfx_SwordVFX_v4 | vfx_SwordVFX_v4, vfx_KassSlash_v0_lite, vfx_Slash_v2_03, FX_Weapon Effect, vfx_Hit_v14 | vfx_SwordVFX_v4 | vfx_SwordVFX_v4, FX_Weapon Effect, vfx_KassSlash_v0_lite, FX_Orange_Slash_1, vfx_Slash_v2_03 | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Orange_Slash_1, FX_Purple_Hit_02, FX_Green_Hit, FX_LightPillar |
| vfx tsunami wave v2 blue | vfx_TsunamiWave_v2_blue | vfx_TsunamiWave_v2_blue | vfx_TsunamiWave_v2_blue, vfx_LevelUp_v2_blue, vfx_SwordVFX_v4, vfx_ArcaneTornado_v1, vfxgraph_StylizedSmoke_v1.6 | vfx_TsunamiWave_v2_blue | vfx_TsunamiWave_v2_blue, FX_LootDrop_Blue, vfx_ArcaneTornado_v1, FX_Purple_Hit_02, vfx_SwordVFX_v4 | FX_LootDrop_Blue | FX_LootDrop_Blue, FX_Green_Hit, FX_Orange_Slash_1, FX_Purple_Hit_02, FX_LightPillar |
| vfxgraph earthbender v7 | vfxgraph_Earthbender_v7 | vfxgraph_Earthbender_v7 | vfxgraph_Earthbender_v7, vfxgraph_StylizedSmoke_v1.6, vfx_MeteorRain_v4, vfx_LevelUp_v2_blue, vfx_ElectricArc_v1 | vfxgraph_Earthbender_v7 | vfxgraph_Earthbender_v7, FX_Weapon Effect, vfx_Fire02_v2, vfx_GroundSlash_v1_green, FX_Magic Door_Gold | FX_Magic Door_Gold | FX_Magic Door_Gold, FX_Weapon Effect, FX_Greenlight_shrink, FX_Green_Hit, FX_Orange_Slash_1 |
| vfxgraph lightning strike07 blue | vfxgraph_LightningStrike07_blue | vfxgraph_LightningStrike07_blue | vfxgraph_LightningStrike07_blue, vfx_ElectricArc_v1, vfx_Lightning01_Hit_orange, vfx_LevelUp_v2_blue, vfx_SwordVFX_v4 | vfxgraph_LightningStrike07_blue | vfxgraph_LightningStrike07_blue, vfx_SwordVFX_v4, vfx_Electricity_Burst_v2, vfx_ElectricArc_v1, FX_Purple_Hit_02 | FX_Green_Hit | FX_Green_Hit, FX_LightPillar, FX_Purple_Hit_02, FX_Magic Door_Gold, FX_LootDrop_Blue |
| vfxgraph stylized smoke v1.6 | vfxgraph_StylizedSmoke_v1.6 | vfxgraph_StylizedSmoke_v1.6 | vfxgraph_StylizedSmoke_v1.6, vfx_DarkOil_Burst_v1, vfx_LevelUp_v2_blue, vfx_Fire02_v2, vfx_Portal_v6 | vfxgraph_StylizedSmoke_v1.6 | vfxgraph_StylizedSmoke_v1.6, vfx_DarkOil_Burst_v1, vfx_LevelUp_v2_blue, vfx_FireAttack_v3_green, vfx_Portal_v6 | vfxgraph_StylizedSmoke_v1.6 | vfxgraph_StylizedSmoke_v1.6, FX_Fireball, FX_Greenlight_shrink, FX_LightPillar, FX_Purple_Hit_02 |
