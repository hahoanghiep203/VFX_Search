# Extraction quality and coverage appendix

All figures use decoded source PNGs from the December 2 stationary run, not contact sheets or model predictions.

- 209 clips, 8,360 PNGs; 0 entirely black frames and 0 non-opaque frames.
- 35 clips are pixel-identical throughout. 47 clips never change by 8 or more channel values across even 0.1% of the image between consecutive samples.
- 6 clips have a reported peak count of zero. GPU readback, static assets, missing external inputs and invisible particles are distinct possibilities; these flags are not removal criteria.
- The change fraction compares each of 39 adjacent pairs using an 8/255 threshold in any RGB channel. It measures visible change against a fixed camera, not semantic correctness; still-visible decals can score zero. No background subtraction or per-particle tracking is claimed.

## Packs

| Source folder | Inventory | Rendered systems | Metadata only |
|---|---:|---:|---:|
| NiagaraExamples | 80 | 59 | 21 |
| MeleeWeaponAura_VFX | 60 | 60 | 0 |
| SwordTrailVFX | 18 | 18 | 0 |
| AbsorbtionFX | 15 | 10 | 5 |
| VFX | 14 | 11 | 3 |
| NSMayanGlyphsFree | 12 | 12 | 0 |
| Vefects | 11 | 10 | 1 |
| Fire_EXP_Vol01_Free | 10 | 10 | 0 |
| 3D_Games_VFX | 8 | 8 | 0 |
| StarterContent | 6 | 6 | 0 |
| FreeNiagaraPack | 5 | 5 | 0 |

## Niagara renderer evidence

Simulation target counts across embedded handles: {'CPU': 710, 'GPU': 120, 'unreported': 47}. Enabled renderer-class occurrences (not distinct assets): {'NiagaraMeshRendererProperties': 250, 'NiagaraSpriteRendererProperties': 509, 'NiagaraRibbonRendererProperties': 125, 'NiagaraLightRendererProperties': 43, 'NiagaraDecalRendererProperties': 27, 'NiagaraComponentRendererProperties': 14, 'NiagaraVolumeRendererProperties': 2}.

## Per-effect quality

| Effect | Distinct RGB frames / 40 | Peak changed area | Peak reported particles | Raw extraction |
|---|---:|---:|---:|---|
| 1steffect | 1 | 0.00% | 3 | [manifest](captures/20261202-080803-9FAF1633/manifest.json) |
| above_crystal_orb_explo | 13 | 0.02% | 10 | [manifest](captures/20261202-080810-55E8FF60/manifest.json) |
| baziercurve | 39 | 0.86% | 1 | [manifest](captures/20261202-080813-022B0FD0/manifest.json) |
| Decals | 1 | 0.00% | 2 | [manifest](captures/20261202-080814-2E6D115D/manifest.json) |
| smoke | 1 | 0.00% | 1000 | [manifest](captures/20261202-080815-2318B778/manifest.json) |
| Smoke2 | 1 | 0.00% | 40000 | [manifest](captures/20261202-080819-777E30B1/manifest.json) |
| snowfall | 39 | 0.19% | 607 | [manifest](captures/20261202-080821-FE2B67C6/manifest.json) |
| vortexparticles | 28 | 0.01% | 623 | [manifest](captures/20261202-080823-56EAAA34/manifest.json) |
| NS_Absorption_Black | 40 | 6.27% | 6618 | [manifest](captures/20261202-080825-39E0BD30/manifest.json) |
| NS_Absorption_Blue | 40 | 14.04% | 3673 | [manifest](captures/20261202-080826-C608873F/manifest.json) |
| NS_Absorption_Green | 40 | 17.07% | 4131 | [manifest](captures/20261202-080829-E6050F92/manifest.json) |
| NS_Absorption_Orange | 40 | 11.06% | 5739 | [manifest](captures/20261202-080831-9C8881DD/manifest.json) |
| NS_Absorption_Pink | 40 | 17.84% | 3680 | [manifest](captures/20261202-080832-0A9E930E/manifest.json) |
| NS_Absorption_Purple | 40 | 11.93% | 4282 | [manifest](captures/20261202-080834-FF938A22/manifest.json) |
| NS_Absorption_Red | 40 | 10.07% | 3263 | [manifest](captures/20261202-080835-B0FDA896/manifest.json) |
| NS_Absorption_Teal | 40 | 8.36% | 2151 | [manifest](captures/20261202-080837-38D9E84C/manifest.json) |
| NS_Absorption_White | 40 | 6.58% | 2790 | [manifest](captures/20261202-080838-D1FB569E/manifest.json) |
| NS_Absorption_Yellow | 40 | 6.25% | 2943 | [manifest](captures/20261202-080840-935BBB94/manifest.json) |
| NS_Sub_EXP_Large_001_01 | 40 | 19.76% | 104 | [manifest](captures/20261202-080842-F44B7B51/manifest.json) |
| NS_Sub_EXP_Mid_002_02 | 40 | 24.55% | 49 | [manifest](captures/20261202-080844-47A89778/manifest.json) |
| NS_Sub_EXP_Small_002 | 40 | 14.94% | 34 | [manifest](captures/20261202-080845-7AB24C2F/manifest.json) |
| NS_Sub_FireLarge_Loop_004 | 39 | 18.09% | 32 | [manifest](captures/20261202-080847-B9833272/manifest.json) |
| NS_Sub_FireMid_Loop_001 | 38 | 2.38% | 14 | [manifest](captures/20261202-080848-3D62C13A/manifest.json) |
| NS_Sub_FireSmall_Loop_001 | 38 | 2.80% | 11 | [manifest](captures/20261202-080849-776471FC/manifest.json) |
| NS_Sub_FireTorch_Loop_002 | 38 | 1.24% | 13 | [manifest](captures/20261202-080851-50B8BAAC/manifest.json) |
| NS_Sub_FireLarge_Rate_004 | 39 | 0.60% | 29 | [manifest](captures/20261202-080852-20CFAB86/manifest.json) |
| NS_Sub_FireMid_Rate_001 | 40 | 5.22% | 47 | [manifest](captures/20261202-080854-E694CE40/manifest.json) |
| NS_Sub_FireSmall_Rate_001 | 36 | 0.03% | 13 | [manifest](captures/20261202-080855-D5EF8EDC/manifest.json) |
| NS_ActiveAtom | 40 | 0.97% | 9750 | [manifest](captures/20261202-080856-DC3DBC5D/manifest.json) |
| NS_EyeColor | 40 | 2.69% | 30473 | [manifest](captures/20261202-080858-0853DD4C/manifest.json) |
| NS_GridFigure | 40 | 6.46% | 250060 | [manifest](captures/20261202-080900-2AF806E4/manifest.json) |
| NS_StarTrack_Medium | 39 | 0.13% | 1218 | [manifest](captures/20261202-080901-39AD55E9/manifest.json) |
| NS_Worm-Hole | 40 | 6.66% | 75218 | [manifest](captures/20261202-080903-9AE218E4/manifest.json) |
| NS_StylizedWeapon_V1_10 | 40 | 1.30% | 174 | [manifest](captures/20261202-080904-FB58339F/manifest.json) |
| NS_StylizedWeapon_V1_11 | 40 | 91.45% | 108 | [manifest](captures/20261202-080906-851B6146/manifest.json) |
| NS_StylizedWeapon_V1_12 | 40 | 1.84% | 174 | [manifest](captures/20261202-080908-5F8A4211/manifest.json) |
| NS_StylizedWeapon_V1_01 | 40 | 97.04% | 192 | [manifest](captures/20261202-080909-264057CC/manifest.json) |
| NS_StylizedWeapon_V1_02 | 40 | 33.43% | 96 | [manifest](captures/20261202-080911-F771F941/manifest.json) |
| NS_StylizedWeapon_V1_03 | 39 | 7.08% | 90 | [manifest](captures/20261202-080912-D2B1CCF4/manifest.json) |
| NS_StylizedWeapon_V1_04 | 40 | 99.49% | 102 | [manifest](captures/20261202-080914-9A79188B/manifest.json) |
| NS_StylizedWeapon_V1_05 | 40 | 100.00% | 114 | [manifest](captures/20261202-080916-E90028A9/manifest.json) |
| NS_StylizedWeapon_V1_06 | 40 | 100.00% | 102 | [manifest](captures/20261202-080917-C4C890E2/manifest.json) |
| NS_StylizedWeapon_V1_07 | 40 | 100.00% | 114 | [manifest](captures/20261202-080919-4A124D54/manifest.json) |
| NS_StylizedWeapon_V1_08 | 40 | 93.78% | 102 | [manifest](captures/20261202-080921-FF2966F0/manifest.json) |
| NS_StylizedWeapon_V1_09 | 39 | 0.34% | 96 | [manifest](captures/20261202-080923-85FA92D6/manifest.json) |
| NS_StylizedWeapon_V2_10 | 40 | 9.77% | 174 | [manifest](captures/20261202-080924-BC187DC8/manifest.json) |
| NS_StylizedWeapon_V2_11 | 40 | 3.38% | 156 | [manifest](captures/20261202-080926-00646E4A/manifest.json) |
| NS_StylizedWeapon_V2_12 | 40 | 89.90% | 162 | [manifest](captures/20261202-080927-D909A055/manifest.json) |
| NS_StylizedWeapon_V2_01 | 40 | 94.80% | 138 | [manifest](captures/20261202-080929-D50ED09F/manifest.json) |
| NS_StylizedWeapon_V2_02 | 40 | 34.40% | 96 | [manifest](captures/20261202-080930-43C98F6F/manifest.json) |
| NS_StylizedWeapon_V2_03 | 40 | 19.65% | 156 | [manifest](captures/20261202-080931-9FC4930A/manifest.json) |
| NS_StylizedWeapon_V2_04 | 40 | 1.31% | 138 | [manifest](captures/20261202-080933-4DB51D3A/manifest.json) |
| NS_StylizedWeapon_V2_05 | 40 | 100.00% | 114 | [manifest](captures/20261202-080934-55E8DE42/manifest.json) |
| NS_StylizedWeapon_V2_06 | 40 | 97.64% | 126 | [manifest](captures/20261202-080936-894F60C9/manifest.json) |
| NS_StylizedWeapon_V2_07 | 40 | 99.93% | 138 | [manifest](captures/20261202-080937-D21E7813/manifest.json) |
| NS_StylizedWeapon_V2_08 | 40 | 2.81% | 126 | [manifest](captures/20261202-080939-E2BE2804/manifest.json) |
| NS_StylizedWeapon_V2_09 | 40 | 0.63% | 111 | [manifest](captures/20261202-080940-8972985E/manifest.json) |
| NS_StylizedWeapon_V3_10 | 40 | 1.39% | 219 | [manifest](captures/20261202-080942-73DE7954/manifest.json) |
| NS_StylizedWeapon_V3_11 | 40 | 3.05% | 201 | [manifest](captures/20261202-080943-0A7C1A30/manifest.json) |
| NS_StylizedWeapon_V3_12 | 40 | 6.34% | 151 | [manifest](captures/20261202-080945-96E50F83/manifest.json) |
| NS_StylizedWeapon_V3_01 | 40 | 100.00% | 138 | [manifest](captures/20261202-080946-F7194BC2/manifest.json) |
| NS_StylizedWeapon_V3_02 | 40 | 18.98% | 96 | [manifest](captures/20261202-080948-E6436804/manifest.json) |
| NS_StylizedWeapon_V3_03 | 40 | 84.67% | 96 | [manifest](captures/20261202-080949-2F357B1E/manifest.json) |
| NS_StylizedWeapon_V3_04 | 40 | 21.20% | 192 | [manifest](captures/20261202-080951-0AC46BE0/manifest.json) |
| NS_StylizedWeapon_V3_05 | 40 | 2.45% | 138 | [manifest](captures/20261202-080952-1FD7400E/manifest.json) |
| NS_StylizedWeapon_V3_06 | 40 | 26.95% | 138 | [manifest](captures/20261202-080954-F5EC3385/manifest.json) |
| NS_StylizedWeapon_V3_07 | 40 | 99.98% | 125 | [manifest](captures/20261202-080955-43A0BC03/manifest.json) |
| NS_StylizedWeapon_V3_08 | 40 | 99.92% | 147 | [manifest](captures/20261202-080957-B9FC8529/manifest.json) |
| NS_StylizedWeapon_V3_09 | 40 | 100.00% | 165 | [manifest](captures/20261202-080958-B4F597F3/manifest.json) |
| NS_StylizedWeapon_V4_10 | 40 | 12.39% | 126 | [manifest](captures/20261202-081000-AB83DC2B/manifest.json) |
| NS_StylizedWeapon_V4_11 | 40 | 8.16% | 108 | [manifest](captures/20261202-081001-B9B373E5/manifest.json) |
| NS_StylizedWeapon_V4_12 | 40 | 13.87% | 174 | [manifest](captures/20261202-081003-30F29BB3/manifest.json) |
| NS_StylizedWeapon_V4_01 | 40 | 14.18% | 192 | [manifest](captures/20261202-081004-68008C50/manifest.json) |
| NS_StylizedWeapon_V4_02 | 40 | 22.62% | 120 | [manifest](captures/20261202-081006-2F1C7D56/manifest.json) |
| NS_StylizedWeapon_V4_03 | 40 | 83.06% | 120 | [manifest](captures/20261202-081007-847A5B4C/manifest.json) |
| NS_StylizedWeapon_V4_04 | 40 | 33.29% | 102 | [manifest](captures/20261202-081008-8E93DAC4/manifest.json) |
| NS_StylizedWeapon_V4_05 | 40 | 3.45% | 114 | [manifest](captures/20261202-081010-D84F833D/manifest.json) |
| NS_StylizedWeapon_V4_06 | 40 | 46.61% | 126 | [manifest](captures/20261202-081011-EBC09611/manifest.json) |
| NS_StylizedWeapon_V4_07 | 40 | 99.17% | 114 | [manifest](captures/20261202-081013-BF42A373/manifest.json) |
| NS_StylizedWeapon_V4_08 | 40 | 100.00% | 102 | [manifest](captures/20261202-081014-94D5CABA/manifest.json) |
| NS_StylizedWeapon_V4_09 | 40 | 99.62% | 114 | [manifest](captures/20261202-081016-5B1EAB34/manifest.json) |
| NS_StylizedWeapon_V5_7 | 40 | 99.08% | 114 | [manifest](captures/20261202-081017-471175FF/manifest.json) |
| NS_StylizedWeapon_V5_10 | 40 | 24.86% | 126 | [manifest](captures/20261202-081019-94E0BB10/manifest.json) |
| NS_StylizedWeapon_V5_11 | 40 | 24.78% | 108 | [manifest](captures/20261202-081020-B42E7B80/manifest.json) |
| NS_StylizedWeapon_V5_12 | 40 | 38.00% | 105 | [manifest](captures/20261202-081021-27E1051B/manifest.json) |
| NS_StylizedWeapon_V5_01 | 40 | 97.39% | 192 | [manifest](captures/20261202-081023-CE04FF34/manifest.json) |
| NS_StylizedWeapon_V5_02 | 40 | 15.83% | 120 | [manifest](captures/20261202-081024-61CF2FD2/manifest.json) |
| NS_StylizedWeapon_V5_03 | 40 | 7.98% | 120 | [manifest](captures/20261202-081025-F40C2AF2/manifest.json) |
| NS_StylizedWeapon_V5_04 | 40 | 25.75% | 102 | [manifest](captures/20261202-081027-67CB520F/manifest.json) |
| NS_StylizedWeapon_V5_05 | 40 | 12.98% | 114 | [manifest](captures/20261202-081028-90903BB5/manifest.json) |
| NS_StylizedWeapon_V5_06 | 40 | 51.55% | 126 | [manifest](captures/20261202-081030-4ACF8DF3/manifest.json) |
| NS_StylizedWeapon_V5_08 | 40 | 99.44% | 102 | [manifest](captures/20261202-081031-6E39B68F/manifest.json) |
| NS_StylizedWeapon_V5_09 | 40 | 99.89% | 114 | [manifest](captures/20261202-081032-4CFCCE66/manifest.json) |
| NS_Dirt_Explosion | 40 | 32.80% | 2433 | [manifest](captures/20261202-081034-E533CC6C/manifest.json) |
| NS_Dirt_Explosion_Medium | 40 | 11.19% | 1178 | [manifest](captures/20261202-081036-D4F6E014/manifest.json) |
| NS_Dirt_Explosion_Small | 40 | 4.80% | 487 | [manifest](captures/20261202-081038-3D005214/manifest.json) |
| NS_Explosion | 40 | 11.22% | 3366 | [manifest](captures/20261202-081040-11DEA958/manifest.json) |
| NS_Explosion_Medium | 40 | 10.77% | 1156 | [manifest](captures/20261202-081041-2021AE07/manifest.json) |
| NS_Explosion_Small | 40 | 9.23% | 397 | [manifest](captures/20261202-081043-BF8DCD43/manifest.json) |
| NS_Footstep_Bubbles | 37 | 5.22% | 9 | [manifest](captures/20261202-081045-4359705E/manifest.json) |
| NS_Footstep_Fire | 40 | 32.66% | 50 | [manifest](captures/20261202-081047-7B14359C/manifest.json) |
| NS_Footstep_Gravel | 40 | 5.57% | 75 | [manifest](captures/20261202-081049-5DA967A4/manifest.json) |
| NS_Footstep_LW | 40 | 2.75% | 3 | [manifest](captures/20261202-081050-132B46E2/manifest.json) |
| NS_Marker_Location | 40 | 6.47% | 4 | [manifest](captures/20261202-081051-7CD9BE14/manifest.json) |
| NS_Marker_Target | 39 | 20.96% | 4 | [manifest](captures/20261202-081053-FA038C80/manifest.json) |
| NS_Boundary | 40 | 11.89% | 31 | [manifest](captures/20261202-081054-F4B42087/manifest.json) |
| NS_Boundary_Box | 40 | 11.07% | 31 | [manifest](captures/20261202-081055-06DF37BF/manifest.json) |
| NS_Boundary_Cylinder | 40 | 9.09% | 31 | [manifest](captures/20261202-081056-09188765/manifest.json) |
| NS_Boundary_Sphere | 40 | 10.98% | 31 | [manifest](captures/20261202-081057-43407925/manifest.json) |
| NS_Bubble_Burst | 38 | 5.25% | 10 | [manifest](captures/20261202-081059-D65C9179/manifest.json) |
| NS_Fire | 40 | 4.42% | 335 | [manifest](captures/20261202-081100-17B5B50A/manifest.json) |
| NS_FireworkBurst | 39 | 5.59% | 2450 | [manifest](captures/20261202-081102-43054A77/manifest.json) |
| NS_HitDissolve | 40 | 5.90% | 515 | [manifest](captures/20261202-081103-FF24419C/manifest.json) |
| NS_SkeletalMeshBones_Burst | 40 | 8.74% | 88 | [manifest](captures/20261202-081105-878B2DDC/manifest.json) |
| NS_SkeletalMeshBones_Loop | 40 | 3.74% | 143 | [manifest](captures/20261202-081107-0BAEB127/manifest.json) |
| NS_SkeletalMeshTris_Burst | 40 | 1.82% | 88 | [manifest](captures/20261202-081109-970BA014/manifest.json) |
| NS_SkeletalMeshTris_Loop | 39 | 0.04% | 120 | [manifest](captures/20261202-081111-91A7BB7A/manifest.json) |
| NS_NDC_Footsteps | 1 | 0.00% | 0 | [manifest](captures/20261202-081112-4FD206D3/manifest.json) |
| NS_NDC_Footsteps_Bubbles | 1 | 0.00% | 0 | [manifest](captures/20261202-081113-EE8FE857/manifest.json) |
| NS_NDC_Footsteps_Fire | 1 | 0.00% | 0 | [manifest](captures/20261202-081115-43AAE7D1/manifest.json) |
| NS_NDC_Impacts | 1 | 0.00% | 0 | [manifest](captures/20261202-081116-3FF521B1/manifest.json) |
| NS_Pickup_Idle | 40 | 22.77% | 11 | [manifest](captures/20261202-081117-E752D41A/manifest.json) |
| NS_Pickup_Spawn | 37 | 34.75% | 39 | [manifest](captures/20261202-081119-377324F9/manifest.json) |
| NS_Pickup_Success | 40 | 59.90% | 39 | [manifest](captures/20261202-081120-7ECFE53A/manifest.json) |
| NS_Pickup_Timeout | 40 | 41.81% | 15 | [manifest](captures/20261202-081121-08C36B01/manifest.json) |
| NS_Player_Buff_Looping | 40 | 13.54% | 137 | [manifest](captures/20261202-081122-9EEF81D5/manifest.json) |
| NS_Player_DeBuff_Looping | 40 | 13.38% | 129 | [manifest](captures/20261202-081124-5AE1D7C7/manifest.json) |
| NS_Player_Electricity_Looping | 40 | 8.59% | 131 | [manifest](captures/20261202-081125-4C5A1D3F/manifest.json) |
| NS_Player_Teleport_In | 37 | 28.78% | 233 | [manifest](captures/20261202-081126-EFE17B63/manifest.json) |
| NS_Player_Teleport_Out | 40 | 7.12% | 243 | [manifest](captures/20261202-081128-52CCC30C/manifest.json) |
| NS_Weapon_Buff_Looping | 40 | 49.81% | 34 | [manifest](captures/20261202-081130-EA16FE5E/manifest.json) |
| NS_Weapon_DeBuff_Looping | 40 | 49.21% | 34 | [manifest](captures/20261202-081131-149AFA0D/manifest.json) |
| NS_TeslaCoil | 40 | 8.27% | 157 | [manifest](captures/20261202-081132-E3D0C002/manifest.json) |
| NS_Dino_Tri_Loop | 40 | 0.07% | 71 | [manifest](captures/20261202-081134-319EB578/manifest.json) |
| NS_Dino_Tris_Color_Burst | 40 | 0.01% | 200 | [manifest](captures/20261202-081135-DB392B68/manifest.json) |
| NS_Chimney_Smoke | 25 | 0.03% | 2 | [manifest](captures/20261202-081137-AE418E87/manifest.json) |
| NS_Smoke_Plume | 32 | 0.00% | 4 | [manifest](captures/20261202-081138-2EF742E6/manifest.json) |
| NS_Spark_Burst | 40 | 3.47% | 187 | [manifest](captures/20261202-081139-D8D7E380/manifest.json) |
| NS_Spark_Continuous | 40 | 7.14% | 278 | [manifest](captures/20261202-081141-3C62E1DC/manifest.json) |
| NS_Spark_Impact_Looping | 40 | 25.30% | 57 | [manifest](captures/20261202-081143-CF0A1B82/manifest.json) |
| NS_Impact_Concrete | 40 | 2.17% | 25 | [manifest](captures/20261202-081144-A7D2B51A/manifest.json) |
| NS_Impact_Glass | 40 | 1.08% | 22 | [manifest](captures/20261202-081146-C9DA88D1/manifest.json) |
| NS_Impact_Metal | 40 | 1.57% | 31 | [manifest](captures/20261202-081148-5CDEDD42/manifest.json) |
| NS_Impact_Wood | 34 | 1.94% | 16 | [manifest](captures/20261202-081149-5A32E743/manifest.json) |
| NS_MuzzleFlash | 40 | 17.00% | 12 | [manifest](captures/20261202-081151-0AACC87A/manifest.json) |
| NS_BulletTracer | 1 | 0.00% | 2 | [manifest](captures/20261202-081153-F6387D61/manifest.json) |
| NS_RocketTrail | 1 | 0.00% | 0 | [manifest](captures/20261202-081154-BFF9FED6/manifest.json) |
| NS_SimpleRibbonTrail | 1 | 0.00% | 1 | [manifest](captures/20261202-081155-FEDA266C/manifest.json) |
| NS_SubUV_Utilities | 4 | 30.53% | 1 | [manifest](captures/20261202-081157-855922D7/manifest.json) |
| NS_ExplosionRoil | 40 | 94.29% | 7220 | [manifest](captures/20261202-081158-02BA08CA/manifest.json) |
| NS_TestSprite | 40 | 12.22% | 5 | [manifest](captures/20261202-081200-A73ADFBC/manifest.json) |
| NS_SmokePuffLight | 35 | 0.00% | 1204 | [manifest](captures/20261202-081202-BE9F91E0/manifest.json) |
| NS_mayan_glyph_UB | 40 | 1.21% | 2118 | [manifest](captures/20261202-081204-DDF4B9F7/manifest.json) |
| NS_mayan_glyph_UC | 40 | 1.34% | 2118 | [manifest](captures/20261202-081205-3253C7BA/manifest.json) |
| NS_mayan_glyph_UD | 40 | 1.23% | 2118 | [manifest](captures/20261202-081207-7ED8FB55/manifest.json) |
| NS_mayan_glyph_UH | 40 | 1.28% | 2118 | [manifest](captures/20261202-081208-DC16A4AA/manifest.json) |
| NS_mayan_glyph_UL | 40 | 1.21% | 2118 | [manifest](captures/20261202-081209-D4D3C553/manifest.json) |
| NS_mayan_glyph_UP | 40 | 1.23% | 2118 | [manifest](captures/20261202-081210-E8291612/manifest.json) |
| NS_mayan_glyph_UQ | 40 | 1.12% | 2118 | [manifest](captures/20261202-081212-0D0B7DD6/manifest.json) |
| NS_mayan_glyph_UR | 40 | 1.35% | 2118 | [manifest](captures/20261202-081213-7232D4EB/manifest.json) |
| NS_mayan_glyph_US | 40 | 1.34% | 2118 | [manifest](captures/20261202-081214-0292A8D8/manifest.json) |
| NS_mayan_glyph_UT | 40 | 1.13% | 2118 | [manifest](captures/20261202-081216-2F9D15E7/manifest.json) |
| NS_mayan_glyph_UV | 40 | 1.37% | 2118 | [manifest](captures/20261202-081217-8C459D02/manifest.json) |
| NS_mayan_glyph_UZ | 40 | 1.35% | 2118 | [manifest](captures/20261202-081218-EE11359E/manifest.json) |
| P_Ambient_Dust | 4 | 0.00% | 64 | [manifest](captures/20261202-081219-5837C2E7/manifest.json) |
| P_Explosion | 40 | 3.12% | 44 | [manifest](captures/20261202-081221-6DA2E252/manifest.json) |
| P_Fire | 33 | 0.28% | 35 | [manifest](captures/20261202-081222-19AA42B8/manifest.json) |
| P_Smoke | 1 | 0.00% | 0 | [manifest](captures/20261202-081223-440355CB/manifest.json) |
| P_Sparks | 40 | 14.44% | 305 | [manifest](captures/20261202-081224-85BA6C90/manifest.json) |
| P_Steam_Lit | 40 | 0.02% | 6 | [manifest](captures/20261202-081226-8179880E/manifest.json) |
| NS_Trail_10 | 1 | 0.00% | 124 | [manifest](captures/20261202-081227-B2A72D55/manifest.json) |
| NS_Trail_11 | 1 | 0.00% | 124 | [manifest](captures/20261202-081228-9DA1DFF1/manifest.json) |
| NS_Trail_12 | 1 | 0.00% | 62 | [manifest](captures/20261202-081229-02148CCA/manifest.json) |
| NS_Trail_13 | 1 | 0.00% | 62 | [manifest](captures/20261202-081231-FEFDE221/manifest.json) |
| NS_Trail_14 | 1 | 0.00% | 124 | [manifest](captures/20261202-081232-8AAF2655/manifest.json) |
| NS_Trail_15 | 1 | 0.00% | 62 | [manifest](captures/20261202-081233-BF45D0EF/manifest.json) |
| NS_Trail_16 | 1 | 0.00% | 62 | [manifest](captures/20261202-081234-F9DED05A/manifest.json) |
| NS_Trail_17 | 1 | 0.00% | 62 | [manifest](captures/20261202-081235-6BD11864/manifest.json) |
| NS_Trail_18 | 1 | 0.00% | 62 | [manifest](captures/20261202-081237-F07D01C8/manifest.json) |
| NS_Trail_01 | 1 | 0.00% | 93 | [manifest](captures/20261202-081238-5ABC65EF/manifest.json) |
| NS_Trail_02 | 1 | 0.00% | 93 | [manifest](captures/20261202-081239-086C8143/manifest.json) |
| NS_Trail_03 | 1 | 0.00% | 39 | [manifest](captures/20261202-081240-2B5870AA/manifest.json) |
| NS_Trail_04 | 1 | 0.00% | 93 | [manifest](captures/20261202-081241-EA415CAF/manifest.json) |
| NS_Trail_05 | 1 | 0.00% | 93 | [manifest](captures/20261202-081243-1EA6E40E/manifest.json) |
| NS_Trail_06 | 1 | 0.00% | 93 | [manifest](captures/20261202-081244-8A351CFA/manifest.json) |
| NS_Trail_07 | 1 | 0.00% | 93 | [manifest](captures/20261202-081245-D2A56D9B/manifest.json) |
| NS_Trail_08 | 1 | 0.00% | 93 | [manifest](captures/20261202-081246-F97C5778/manifest.json) |
| NS_Trail_09 | 1 | 0.00% | 62 | [manifest](captures/20261202-081248-19792C4F/manifest.json) |
| NS_Trail_Cosmos | 27 | 16.05% | 54 | [manifest](captures/20261202-081249-2497E023/manifest.json) |
| NS_Trail_Dark | 30 | 0.24% | 90 | [manifest](captures/20261202-081250-8A4E091F/manifest.json) |
| NS_Trail_Earth | 1 | 0.00% | 96 | [manifest](captures/20261202-081251-BF764C3B/manifest.json) |
| NS_Trail_Electric | 1 | 0.00% | 84 | [manifest](captures/20261202-081252-0D9833FE/manifest.json) |
| NS_Trail_Fire | 31 | 90.46% | 54 | [manifest](captures/20261202-081254-4B4FF8F1/manifest.json) |
| NS_Trail_Ice | 1 | 0.00% | 96 | [manifest](captures/20261202-081255-24F4E75C/manifest.json) |
| NS_Trail_Nature | 32 | 42.49% | 36 | [manifest](captures/20261202-081256-6C550CC1/manifest.json) |
| NS_Trail_Sound | 1 | 0.00% | 60 | [manifest](captures/20261202-081258-9177F55C/manifest.json) |
| NS_Trail_Void | 31 | 0.28% | 54 | [manifest](captures/20261202-081259-AF643D55/manifest.json) |
| NS_Trail_Water | 30 | 0.52% | 90 | [manifest](captures/20261202-081300-0AD832D2/manifest.json) |
| NS_Blood | 40 | 11.14% | 139 | [manifest](captures/20261202-081301-168C9627/manifest.json) |
| NS_Crush01 | 40 | 6.73% | 400 | [manifest](captures/20261202-081303-3BF66E65/manifest.json) |
| NS_Crush02 | 40 | 4.76% | 625 | [manifest](captures/20261202-081304-0B63C128/manifest.json) |
| NS_FallingLeaves | 1 | 0.00% | 9 | [manifest](captures/20261202-081305-0E88A568/manifest.json) |
| NS_FireBig | 40 | 10.18% | 235 | [manifest](captures/20261202-081307-41F1BA15/manifest.json) |
| NS_Fireflies | 27 | 0.00% | 9 | [manifest](captures/20261202-081308-93CC0688/manifest.json) |
| NS_FireSmall | 40 | 10.41% | 82 | [manifest](captures/20261202-081310-7D5EF900/manifest.json) |
| NS_FireTiny | 40 | 5.20% | 33 | [manifest](captures/20261202-081311-46E223D2/manifest.json) |
| NS_Hit01 | 40 | 11.60% | 135 | [manifest](captures/20261202-081313-1C601E2E/manifest.json) |
| NS_Hit02 | 40 | 11.20% | 105 | [manifest](captures/20261202-081314-2A4BFDEB/manifest.json) |
| NS_Smoke | 40 | 8.84% | 79 | [manifest](captures/20261202-081315-445CE14D/manifest.json) |

[Machine-readable quality measurements](pixel-quality.json) · [Pipeline report](REPORT.md)
