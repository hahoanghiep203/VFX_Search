# Dataset audit: local Gemma full-frame dataset

## Summary
- raw_multik_files: 44
- frame_folders: 44
- per_effect_json_files: 44
- contact_sheet_folders: 44
- database_effects: 44
- database_effectCount_field: 44
- qwen_database_effects: 44
- qwen_database_effectCount_field: 44
- normal embedding lengths: {2048: 44}
- qwen embedding lengths: {2560: 44}
- raw component count distribution: {11: 2, 5: 2, 8: 3, 9: 2, 6: 2, 3: 3, 1: 19, 2: 10, 10: 1}
- raw component frame count distribution: {40: 144}

## Structural checks
- PASS: no ID mismatches, empty generated fields, malformed K schema, malformed raw MultiK component frames, bad frame/contact-sheet counts, or bad embedding vectors found.

## Semantic review flags
These are heuristic flags for manual review, not guaranteed errors. The visual palette is estimated from rendered contact sheets after filtering dark/background pixels.
- FX_Orange_Slash_1: id_color_vs_visual_palette; id_colors=['orange']; visual_palette={'cyan': 0.4671, 'blue': 0.3675, 'white': 0.1312, 'red': 0.0342, 'orange': 0.0001}
  Description: FX Orange Slash 1. The effect rapidly initiates with three glowing red/orange arcs, which quickly resolves into a sustained, bright cyan horizontal line. This combination of a directional burst followed by a persistent glowing line suggests a powerful slash or energy beam, ideal for visualizing melee combat attacks or targeted abilities.
- FX_Weapon Effect: ambiguous_multi_effect_description
  Description: FX Weapon Effect. This VFX sequence showcases two distinct energy attacks: a fiery, upward-shooting burst of orange and red flames, and a uniform, bright blue light flash. The effects are suitable for high-impact weapon strikes, such as a powerful magic blast or a charged energy discharge.
- vfx_MagicOrb02_Tut: description_color_vs_visual_palette; description_colors=['gold', 'orange']; visual_palette={'cyan': 0.4422, 'blue': 0.4137, 'white': 0.1244, 'orange': 0.0197}
  Description: vfx MagicOrb02 Tut. A glowing, ethereal orb of fine orange and gold particles pulses gently within a semi-translucent, spherical structure. It appears to charge up slowly before diffusing, making it suitable for magic spell casting, healing buffs, or mysterious resource collection pickups.

## Benchmark query checks
- Query counts: {'baseline': 10, 'extended': 10, 'noisy': 10} (30 unique texts)
- Target label issues: 0
- Query K cache entries: 74
- Query K cache issues for benchmark_plus queries: 0
- PASS: benchmark query labels resolve to generated database IDs, strict targets are included in relaxed targets, and cached heuristic query K entries are populated.
