# Unity VFX caption comparison

This comparison contains the 96 saved captions from the final eight-model benchmark. Each section shows the exact contact sheet sent to all eight models. The panels are chronological, read across the top row and then across the bottom row.

Ranks refer to the visually grounded query printed above each image. Caption rank uses BM25 over captions alone. Pipeline lexical rank also uses prefab names.

[Benchmark overview](VLM_PIPELINE_BENCHMARK.md) · [All 12 contact sheets at a glance](../Unity%20CLI/VFXData/VLMBenchmark/overview.jpg)

## Raw test outputs

- [Input manifest](../Unity%20CLI/VFXData/VLMBenchmark/input/manifest.json)
- [Full rankings and baselines](../Unity%20CLI/VFXData/VLMBenchmark/summary.json)
- [HTTP validation](../Unity%20CLI/VFXData/VLMBenchmark/http-smoke.json)
- [qwen38 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/qwen38.json)
- [qwen36 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/qwen36.json)
- [qwen35 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/qwen35.json)
- [gemma26 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/gemma26.json)
- [gemma12 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/gemma12.json)
- [minicpm47 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/minicpm47.json)
- [minicpmo captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/minicpmo.json)
- [lfm3 captions and run data](../Unity%20CLI/VFXData/VLMBenchmark/lfm3.json)
- [qwen38 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/qwen38.stage2.json)
- [qwen36 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/qwen36.stage2.json)
- [qwen35 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/qwen35.stage2.json)
- [gemma26 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/gemma26.stage2.json)
- [gemma12 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/gemma12.stage2.json)
- [minicpm47 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/minicpm47.stage2.json)
- [minicpmo Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/minicpmo.stage2.json)
- [lfm3 Stage 2 database](../Unity%20CLI/VFXData/VLMBenchmark/lfm3.stage2.json)

## FX_Fireball

Visual query — orange glowing fiery ball with a short trail of sparks

![Exact model input for FX_Fireball](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_01.jpg)

Original views · [Frame 5](../Unity%20CLI/VFXData/Frames_JPG/FX_Fireball__c6a8cd49602f/FX_Fireball__c6a8cd49602f_5_1.jpg) · [Frame 12](../Unity%20CLI/VFXData/Frames_JPG/FX_Fireball__c6a8cd49602f/FX_Fireball__c6a8cd49602f_12_1.jpg) · [Frame 30](../Unity%20CLI/VFXData/Frames_JPG/FX_Fireball__c6a8cd49602f/FX_Fireball__c6a8cd49602f_30_1.jpg) · [Frame 39](../Unity%20CLI/VFXData/Frames_JPG/FX_Fireball__c6a8cd49602f/FX_Fireball__c6a8cd49602f_39_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

94.474 s | 35 tokens | Caption rank 1 | Pipeline lexical rank 1

> Two glowing orange spheres with trailing sparks move horizontally across a dark gray background. The spheres remain stationary in position across the frames, while their trailing sparks subtly shift and fade.

### Qwen3.6 35B-A3B UD-Q3_K_M

26.743 s | 27 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing orange-red spherical projectile with trailing sparks moves horizontally across a neutral background, maintaining consistent shape and luminosity throughout its trajectory.

### Qwen3.5 9B Q4_K_M

36.727 s | 50 tokens | Caption rank 1 | Pipeline lexical rank 1

> A fiery, spherical object with trailing sparks moves diagonally across the frame, maintaining consistent size and motion direction across all four frames. The effect features glowing orange and red hues with dynamic particle trails, suggesting high-speed movement through a neutral gray environment.

### Gemma 4 26B-A4B UD-Q3_K_M

27.765 s | 22 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing orange-red sphere of fire and sparks appears to drift slightly to the right across four frames.

### Gemma 4 12B Q4_K_M

17.432 s | 36 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing orange and yellow sphere moves from left to right, trailing a streak of sparks and light. The sphere maintains its shape and color while its position shifts across the frame.

### MiniCPM-V 4.7 35B-A3B IQ3_M

42.370 s | 58 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing orange-red spherical core emits thin, radiating lines of light that extend outward, creating a dynamic, starburst-like effect. The core and its radiating lines remain consistent in shape and color across the frames, with subtle variations in the intensity and spread of the emitted light.

### MiniCPM-o 4.5 Q4_K_M

23.365 s | 23 tokens | Caption rank 1 | Pipeline lexical rank 1

> A fiery orange-red spherical object streaks diagonally with glowing trails, maintaining consistent motion and intensity across frames.

### LFM3-Omni 2B Q4_K_M

26.453 s | 62 tokens | Caption rank 1 | Pipeline lexical rank 1

> Two glowing orange‑red spherical objects, each trailing a fan of bright orange streaks, appear in a left‑to‑right pair in both frames. The spheres remain roughly stationary in position but the trailing light trails shift and grow slightly between the top and bottom frames, indicating a small motion blur.

## FX_Green_Hit

Visual query — small lime green impact flash with radiating sparks

![Exact model input for FX_Green_Hit](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_02.jpg)

Original views · [Frame 1](../Unity%20CLI/VFXData/Frames_JPG/FX_Green_Hit__4d39364c3452/FX_Green_Hit__4d39364c3452_1_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/FX_Green_Hit__4d39364c3452/FX_Green_Hit__4d39364c3452_11_1.jpg) · [Frame 21](../Unity%20CLI/VFXData/Frames_JPG/FX_Green_Hit__4d39364c3452/FX_Green_Hit__4d39364c3452_21_1.jpg) · [Frame 31](../Unity%20CLI/VFXData/Frames_JPG/FX_Green_Hit__4d39364c3452/FX_Green_Hit__4d39364c3452_31_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.457 s | 39 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, bright green and yellow starburst effect appears in the center of the frame, featuring thin, radiating lines. The effect remains static in position and size across the visible frames.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.867 s | 22 tokens | Caption rank 1 | Pipeline lexical rank 1

> A bright yellow-green starburst with radiating red-orange spikes appears and expands slightly against a neutral background.

### Qwen3.5 9B Q4_K_M

1.227 s | 53 tokens | Caption rank 3 | Pipeline lexical rank 3

> A small, bright yellow-green particle with red streaks appears in the center of the upper panel, emitting faint rays as it hovers against a muted brown background. The effect remains static across all visible frames, showing no motion or change in position or intensity.

### Gemma 4 26B-A4B UD-Q3_K_M

0.660 s | 26 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, bright green light burst with orange lens flare streaks appears in the center of the frame, momentarily expanding before vanishing.

### Gemma 4 12B Q4_K_M

1.232 s | 39 tokens | Caption rank 4 | Pipeline lexical rank 1

> A small, glowing orange and yellow star-shaped spark appears in the center and expands outward while rotating clockwise. It transitions from a concentrated point into a larger, more diffuse burst of light.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.683 s | 38 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, bright lens flare with green and orange hues appears in the center, radiating thin light streaks. The flare remains stationary and consistent in shape and color across the frames.

### MiniCPM-o 4.5 Q4_K_M

0.785 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, bright green and yellow starburst effect with red streaks appears centered, gradually shifting slightly and dimming slightly across the frames.

### LFM3-Omni 2B Q4_K_M

0.514 s | 69 tokens | Caption rank 3 | Pipeline lexical rank 3

> A small, bright yellow‑green light source sits near the center of the frame, surrounded by a radial burst of orange and green rays that radiate outward like a starburst or lens flare. The effect is centered in the upper‑middle region and gradually fades toward the edges, becoming a faint glow at the top and bottom borders.

## vfx_ArcanePortal_v1_purple

Visual query — pale violet energy wrapping around a swirling circular vortex

![Exact model input for vfx_ArcanePortal_v1_purple](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_03.jpg)

Original views · [Frame 10](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v1_purple__659b1c8686ba/vfx_ArcanePortal_v1_purple__659b1c8686ba_10_1.jpg) · [Frame 13](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v1_purple__659b1c8686ba/vfx_ArcanePortal_v1_purple__659b1c8686ba_13_1.jpg) · [Frame 23](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v1_purple__659b1c8686ba/vfx_ArcanePortal_v1_purple__659b1c8686ba_23_1.jpg) · [Frame 34](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v1_purple__659b1c8686ba/vfx_ArcanePortal_v1_purple__659b1c8686ba_34_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.998 s | 52 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of white and purple energy forms a cylindrical shape, with bright, jagged lightning-like arcs flickering around its base. The effect intensifies over time, with the energy becoming brighter and more chaotic, and the surrounding ripples expanding outward.

### Qwen3.6 35B-A3B UD-Q3_K_M

2.002 s | 36 tokens | Caption rank 3 | Pipeline lexical rank 3

> A translucent cylindrical vortex of swirling white and purple energy spirals downward, emitting jagged, glowing tendrils that crackle and dissipate as they extend outward from the base.

### Qwen3.5 9B Q4_K_M

0.910 s | 36 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling, translucent vortex with glowing white and purple energy lines rotates upward from a dark base, emitting faint sparks and expanding outward in a fluid, dynamic motion across the sequence.

### Gemma 4 26B-A4B UD-Q3_K_M

0.642 s | 27 tokens | Caption rank 2 | Pipeline lexical rank 2

> A swirling, white and light-purple energy vortex spirals upward in a cylindrical motion, expanding and intensifying in brightness as it rotates.

### Gemma 4 12B Q4_K_M

1.220 s | 40 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing white and purple energy effect spirals upward in a cylindrical shape, expanding and swirling outward as it rises. The effect transitions from a concentrated core to a wider, more diffuse ring of light.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.335 s | 34 tokens | Caption rank 4 | Pipeline lexical rank 4

> A glowing, ribbon-like effect in white and purple swirls and pulses around the base of a transparent cylindrical object, expanding and shifting its shape dynamically across the frames.

### MiniCPM-o 4.5 Q4_K_M

0.767 s | 30 tokens | Caption rank 3 | Pipeline lexical rank 3

> Glowing white and purple electric-like lines swirl and pulse around a transparent cylindrical shape, with dynamic, erratic motion and shifting intensity across frames.

### LFM3-Omni 2B Q4_K_M

0.609 s | 112 tokens | token limit | Caption rank 1 | Pipeline lexical rank 1

> Four frames show a translucent, cylindrical glass filled with swirling, ribbon-like streaks of light. The dominant colors are white and pale lavender/purple, with faint gray reflections on the glass. The glowing lines form concentric, spiral-like loops that rotate and flow around the cylinder, creating a vortex-like motion. The effect is visible in all four frames, with the light streaks shifting position and intensity from frame to frame, most noticeably the brightest, most concentrated streak appearing in the right-side frame of the bottom row.

## vfx_ArcanePortal_v8_Green

Visual query — bright lime green vortex with concentric swirling rings

![Exact model input for vfx_ArcanePortal_v8_Green](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_04.jpg)

Original views · [Frame 8](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v8_Green__4cdb6fb44e70/vfx_ArcanePortal_v8_Green__4cdb6fb44e70_8_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v8_Green__4cdb6fb44e70/vfx_ArcanePortal_v8_Green__4cdb6fb44e70_11_1.jpg) · [Frame 25](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v8_Green__4cdb6fb44e70/vfx_ArcanePortal_v8_Green__4cdb6fb44e70_25_1.jpg) · [Frame 35](../Unity%20CLI/VFXData/Frames_JPG/vfx_ArcanePortal_v8_Green__4cdb6fb44e70/vfx_ArcanePortal_v8_Green__4cdb6fb44e70_35_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.669 s | 44 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of bright green and white energy forms a spiraling, funnel-like shape. The effect rotates and pulses, with the luminous rings and streaks shifting and expanding outward from the center across the frames.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.556 s | 22 tokens | Caption rank 1 | Pipeline lexical rank 1

> A translucent, cylindrical vortex of swirling green and white energy pulses and rotates with increasing intensity across the sequence.

### Qwen3.5 9B Q4_K_M

1.249 s | 54 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of bright green and yellow energy forms a cylindrical shape with glowing, ribbon-like tendrils that twist and rotate dynamically. The effect pulses outward in concentric rings while maintaining its central columnar structure, creating a hypnotic, fluid motion across all frames.

### Gemma 4 26B-A4B UD-Q3_K_M

0.835 s | 41 tokens | Caption rank 3 | Pipeline lexical rank 3

> A swirling, glowing yellow and green vortex of light expands and rotates around a central dark, metallic ring structure. The luminous energy pulses and flows in circular motions, intensifying in brightness as the sequence progresses.

### Gemma 4 12B Q4_K_M

1.041 s | 32 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing green and white circular ripple expands outward from a central point, with the concentric rings becoming wider and more distorted as they move away from the center.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.326 s | 35 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling, spiral vortex of bright green and white light rotates around a central, transparent cylindrical structure, with the luminous trails becoming more defined and dynamic across the sequence.

### MiniCPM-o 4.5 Q4_K_M

0.746 s | 24 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling green and yellow vortex with glowing white lines rotates and pulses, maintaining consistent motion and color intensity across frames.

### LFM3-Omni 2B Q4_K_M

0.465 s | 80 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling, vortex-like fluid effect radiates from the base of a transparent glass cylinder, rendered in bright lime green and white with thin glowing streaks. The green swirls expand outward in concentric rings, while the white light trails spiral and flow around the glass, creating a dynamic, rotating motion that is most prominent at the bottom of the frame and fades toward the top.

## vfxgraph_LightningStrike07_blue

Visual query — blue lightning bolt striking down into a bright flash

![Exact model input for vfxgraph_LightningStrike07_blue](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_05.jpg)

Original views · [Frame 7](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_LightningStrike07_blue__b6c1b8351e74/vfxgraph_LightningStrike07_blue__b6c1b8351e74_7_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_LightningStrike07_blue__b6c1b8351e74/vfxgraph_LightningStrike07_blue__b6c1b8351e74_11_1.jpg) · [Frame 21](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_LightningStrike07_blue__b6c1b8351e74/vfxgraph_LightningStrike07_blue__b6c1b8351e74_21_1.jpg) · [Frame 31](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_LightningStrike07_blue__b6c1b8351e74/vfxgraph_LightningStrike07_blue__b6c1b8351e74_31_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.816 s | 47 tokens | Caption rank 1 | Pipeline lexical rank 1

> A bright blue, spherical energy burst with a jagged white lightning bolt striking into it appears in the top two frames. The effect expands and intensifies, with the surrounding blue glow growing larger and more diffuse in the second frame.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.733 s | 34 tokens | Caption rank 1 | Pipeline lexical rank 1

> A jagged, white lightning bolt strikes downward into a glowing blue circular impact zone on a flat surface, with the blue energy expanding and intensifying in each frame.

### Qwen3.5 9B Q4_K_M

1.182 s | 51 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, jagged lightning bolt strikes downward onto a surface, creating a glowing, crackling energy burst at the point of impact. The effect features sharp angular geometry with bright cyan highlights and radiating blue sparks that pulse outward from the central glow.

### Gemma 4 26B-A4B UD-Q3_K_M

0.830 s | 43 tokens | Caption rank 1 | Pipeline lexical rank 1

> A bright blue bolt of lightning strikes downward, creating a glowing, circular energy ripple on the ground upon impact. The lightning bolt's jagged shape and the intensity of the blue glow fluctuate slightly across the frames.

### Gemma 4 12B Q4_K_M

1.361 s | 49 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, glowing geometric cluster of shards and lines appears and expands, with a white, jagged lightning-like bolt striking into its center. The effect transitions from a concentrated point of light into a larger, more dispersed collection of blue fragments.

### MiniCPM-V 4.7 35B-A3B IQ3_M

5.195 s | 59 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, jagged lightning bolt strikes downward, culminating in a glowing blue circular impact effect with radiating geometric shards that appear and fade. The dominant colors are blue and white, with the motion proceeding from the top down to the impact point, where the geometry fragments and dissipates.

### MiniCPM-o 4.5 Q4_K_M

0.731 s | 24 tokens | Caption rank 4 | Pipeline lexical rank 1

> Blue electric sparks and jagged energy tendrils pulse and shift downward, with intensity and particle dispersion increasing across frames.

### LFM3-Omni 2B Q4_K_M

0.453 s | 77 tokens | Caption rank 1 | Pipeline lexical rank 1

> Two blue glowing bursts, each formed by a jagged, angular white/blue lightning-like shape, appear side by side and then move downward, with the left burst slightly larger and more diffuse than the right. The bright blue cores radiate outward into a soft halo, and the angular geometry contracts and shifts position as the frames progress, indicating a downward motion of the effect.

## Shield01_Orange

Visual query — translucent sphere with a pale hexagonal honeycomb shield

![Exact model input for Shield01_Orange](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_06.jpg)

Original views · [Frame 1](../Unity%20CLI/VFXData/Frames_JPG/Shield01_Orange__34bd8eda6467/Shield01_Orange__34bd8eda6467_1_1.jpg) · [Frame 14](../Unity%20CLI/VFXData/Frames_JPG/Shield01_Orange__34bd8eda6467/Shield01_Orange__34bd8eda6467_14_1.jpg) · [Frame 26](../Unity%20CLI/VFXData/Frames_JPG/Shield01_Orange__34bd8eda6467/Shield01_Orange__34bd8eda6467_26_1.jpg) · [Frame 39](../Unity%20CLI/VFXData/Frames_JPG/Shield01_Orange__34bd8eda6467/Shield01_Orange__34bd8eda6467_39_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.775 s | 45 tokens | Caption rank 1 | Pipeline lexical rank 1

> A translucent, faceted sphere composed of a hexagonal wireframe mesh with muted blue, purple, and brown tones appears in the upper right, then duplicates to the lower left, and finally shifts to the lower right.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.923 s | 37 tokens | Caption rank 1 | Pipeline lexical rank 1

> A translucent, spherical object composed of a hexagonal grid pattern floats and shifts position across the frame, maintaining its geometric structure while changing location from upper right to lower left and right.

### Qwen3.5 9B Q4_K_M

1.466 s | 60 tokens | Caption rank 1 | Pipeline lexical rank 1

> A spherical object with a hexagonal wireframe pattern and iridescent interior floats across the screen, moving from right to left in the first frame and then appearing in two positions in the second frame. The sphere maintains its geometric structure and color gradient throughout, with no additional motion or transformation observed.

### Gemma 4 26B-A4B UD-Q3_K_M

0.672 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> A translucent, spherical lattice structure composed of hexagonal cells moves across a dark brown surface, appearing to grow in size and brightness as it travels.

### Gemma 4 12B Q4_K_M

1.195 s | 41 tokens | Caption rank 3 | Pipeline lexical rank 3

> A spherical, geodesic-patterned object with red, blue, and grey facets moves horizontally from the right to the left across the frame. The sphere maintains its shape and color while shifting its position.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.709 s | 46 tokens | Caption rank 1 | Pipeline lexical rank 1

> A translucent, geodesic sphere with a hexagonal grid pattern appears and duplicates itself. The sphere has a dominant grayish-white outline with subtle iridescent blue and purple hues inside, remaining static in position once appeared.

### MiniCPM-o 4.5 Q4_K_M

0.798 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> A wireframe hexagonal sphere rotates slowly, displaying subtle color shifts within its facets against a neutral background; no significant change occurs across frames.

### LFM3-Omni 2B Q4_K_M

0.528 s | 92 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glossy, iridescent hexagonal honeycomb sphere with a rainbow gradient (blue, teal, green, purple, and red) on its surface is shown in four frames. It moves from the left side of the top frame to the right side in the top frame, then shifts left again in the bottom frame, and finally settles back to the right in the bottom frame, indicating a left‑to‑right sliding motion across the sequence.

## vfx_TsunamiWave_v2_blue

Visual query — glowing blue particle mass breaking apart and fading

![Exact model input for vfx_TsunamiWave_v2_blue](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_07.jpg)

Original views · [Frame 3](../Unity%20CLI/VFXData/Frames_JPG/vfx_TsunamiWave_v2_blue__1d308568fbc6/vfx_TsunamiWave_v2_blue__1d308568fbc6_3_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/vfx_TsunamiWave_v2_blue__1d308568fbc6/vfx_TsunamiWave_v2_blue__1d308568fbc6_11_1.jpg) · [Frame 22](../Unity%20CLI/VFXData/Frames_JPG/vfx_TsunamiWave_v2_blue__1d308568fbc6/vfx_TsunamiWave_v2_blue__1d308568fbc6_22_1.jpg) · [Frame 31](../Unity%20CLI/VFXData/Frames_JPG/vfx_TsunamiWave_v2_blue__1d308568fbc6/vfx_TsunamiWave_v2_blue__1d308568fbc6_31_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.107 s | 31 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, wireframe mesh object with a trailing particle effect moves across the frame. The object and its trail shrink and fade out over the sequence.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.715 s | 30 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing blue, crystalline blob with a web-like surface structure moves across a neutral background, gradually dissolving into scattered particles and fading away.

### Qwen3.5 9B Q4_K_M

1.414 s | 63 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing blue, wireframe-like object with a crystalline or cellular texture moves across a neutral background, leaving behind a trail of fading particles that dissipate over time. The object appears to be in motion, transitioning from a more defined shape to a scattered, less structured form as it progresses through the sequence.

### Gemma 4 26B-A4B UD-Q3_K_M

0.658 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, glowing, web-like particle effect expands and dissipates, moving from a concentrated cluster to a wider, more diffuse shape.

### Gemma 4 12B Q4_K_M

0.976 s | 30 tokens | Caption rank 5 | Pipeline lexical rank 4

> A blue, wireframe-like geometric shape appears to move and rotate, shrinking and fragmenting into smaller pieces as it progresses through the sequence.

### MiniCPM-V 4.7 35B-A3B IQ3_M

5.028 s | 52 tokens | Caption rank 4 | Pipeline lexical rank 3

> A glowing blue, wireframe mesh object deforms and shatters into scattered particles, transitioning from a cohesive, irregular shape to dispersed fragments. The effect is dominated by bright blue lines and dots against a neutral background, with motion progressing from contraction to explosion.

### MiniCPM-o 4.5 Q4_K_M

0.814 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> Glowing blue wireframe jellyfish-like shapes drift and disintegrate into particles, fading from larger forms to scattered fragments over time.

### LFM3-Omni 2B Q4_K_M

0.455 s | 77 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, wireframe-style mesh with a network of polygonal lines forms two rounded, blob-like objects that appear to be colliding or exploding, with small particle splatters trailing behind each. Across the top frame the objects are larger and more intact, while in the bottom frame they shrink and scatter into smaller, more dispersed fragments, showing motion of destruction/explosion.

## vfxgraph_StylizedSmoke_v1.6

Visual query — dark black billowing smoke plume rising from a point

![Exact model input for vfxgraph_StylizedSmoke_v1.6](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_08.jpg)

Original views · [Frame 1](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_StylizedSmoke_v1.6__67a731e53a24/vfxgraph_StylizedSmoke_v1.6__67a731e53a24_1_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_StylizedSmoke_v1.6__67a731e53a24/vfxgraph_StylizedSmoke_v1.6__67a731e53a24_11_1.jpg) · [Frame 22](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_StylizedSmoke_v1.6__67a731e53a24/vfxgraph_StylizedSmoke_v1.6__67a731e53a24_22_1.jpg) · [Frame 35](../Unity%20CLI/VFXData/Frames_JPG/vfxgraph_StylizedSmoke_v1.6__67a731e53a24/vfxgraph_StylizedSmoke_v1.6__67a731e53a24_35_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

3.608 s | 67 tokens | Caption rank 2 | Pipeline lexical rank 1

> A dark, irregular black mass with a soft, smoky texture appears in the upper right, then splits into two distinct, vertically elongated plumes in the lower frames. The plumes exhibit a slight upward drift and a subtle, wispy dissipation at their edges, with faint grayish highlights visible within the darker forms.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.798 s | 38 tokens | Caption rank 2 | Pipeline lexical rank 1

> A dark, amorphous ink-like shape drifts and dissipates into smaller, wispy fragments against a neutral background, transitioning from a dense cluster to scattered, translucent tendrils.

### Qwen3.5 9B Q4_K_M

1.460 s | 61 tokens | Caption rank 1 | Pipeline lexical rank 1

> A dark, amorphous smoke-like plume rises and disperses upward, transitioning from a compact form to a more fragmented, wispy shape as it ascends. The effect is rendered in shades of black and gray against a neutral background, with subtle variations in density and opacity throughout its motion.

### Gemma 4 26B-A4B UD-Q3_K_M

0.591 s | 22 tokens | Caption rank 1 | Pipeline lexical rank 1

> A dark, smoky plume of black and grey particles expands and drifts upward in a swirling, irregular motion.

### Gemma 4 12B Q4_K_M

1.067 s | 34 tokens | Caption rank 2 | Pipeline lexical rank 1

> A dark, irregular, smoky mass with jagged edges moves diagonally downward and to the right, transitioning from a solid black shape into a more dispersed, translucent gray form.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.347 s | 40 tokens | Caption rank 4 | Pipeline lexical rank 1

> A dark, smoky cloud effect in black and gray tones expands and disperses downward, breaking into smaller, fragmented particles as it progresses. The shape becomes less dense and more scattered over time.

### MiniCPM-o 4.5 Q4_K_M

0.827 s | 30 tokens | Caption rank 1 | Pipeline lexical rank 1

> Dark, amorphous smoke-like shapes drift and expand across a neutral gray background, with subtle variations in density and form from frame to frame.

### LFM3-Omni 2B Q4_K_M

0.406 s | 66 tokens | Caption rank 2 | Pipeline lexical rank 1

> A dark, irregular ink-like blob with a thin tail or streamer extends upward from its lower portion, appearing to flow or trail upward. Across the four frames the blob shifts position and its edges soften, growing larger and more diffuse as it moves from the lower-left toward the lower-right, indicating a flowing, expanding motion.

## vfx_MeteorRain_v4

Visual query — thin yellow green streaks falling into small green splashes

![Exact model input for vfx_MeteorRain_v4](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_09.jpg)

Original views · [Frame 1](../Unity%20CLI/VFXData/Frames_JPG/vfx_MeteorRain_v4__d13abe5c2498/vfx_MeteorRain_v4__d13abe5c2498_1_1.jpg) · [Frame 18](../Unity%20CLI/VFXData/Frames_JPG/vfx_MeteorRain_v4__d13abe5c2498/vfx_MeteorRain_v4__d13abe5c2498_18_1.jpg) · [Frame 29](../Unity%20CLI/VFXData/Frames_JPG/vfx_MeteorRain_v4__d13abe5c2498/vfx_MeteorRain_v4__d13abe5c2498_29_1.jpg) · [Frame 35](../Unity%20CLI/VFXData/Frames_JPG/vfx_MeteorRain_v4__d13abe5c2498/vfx_MeteorRain_v4__d13abe5c2498_35_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.639 s | 43 tokens | Caption rank 1 | Pipeline lexical rank 2

> A bright green, irregular splat with radiating streaks appears and expands, accompanied by a thin, bright yellow-green streak that moves downward. The green splat grows larger and more diffuse in subsequent frames.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.852 s | 33 tokens | Caption rank 1 | Pipeline lexical rank 1

> Bright green splatters and small dark debris scatter across the frame, accompanied by thin yellow streaks that appear to be projectiles or sparks moving rapidly through the scene.

### Qwen3.5 9B Q4_K_M

1.232 s | 54 tokens | Caption rank 2 | Pipeline lexical rank 2

> Green splatters and streaks appear to fall or explode across a neutral background, with motion implied by their scattered positions and trailing lines. The effect evolves from sparse, small droplets to larger, more dispersed bursts, suggesting an expanding or intensifying impact over time.

### Gemma 4 26B-A4B UD-Q3_K_M

0.568 s | 23 tokens | Caption rank 5 | Pipeline lexical rank 5

> Green, irregular-shaped particles burst and scatter outward from a central point, appearing to fall or drift downward.

### Gemma 4 12B Q4_K_M

1.366 s | 47 tokens | Caption rank 1 | Pipeline lexical rank 2

> Green and yellow particles burst outward from a central point, expanding and dissipating as they move across the surface. The effect transitions from a concentrated cluster of bright green and yellow sparks into a wider, more dispersed spray of green fragments.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.303 s | 41 tokens | Caption rank 1 | Pipeline lexical rank 2

> Yellow streaks of light descend and impact an unseen surface, exploding into bright green splatters and scattered debris. The green impact effects expand and fade, leaving behind smaller, dark green particulate matter.

### MiniCPM-o 4.5 Q4_K_M

0.856 s | 33 tokens | Caption rank 2 | Pipeline lexical rank 2

> Green splatters and streaks appear on a gray surface, with yellow streaks impacting and spreading outward in a dynamic, spatter-based motion across the frames.

### LFM3-Omni 2B Q4_K_M

0.343 s | 54 tokens | Caption rank 5 | Pipeline lexical rank 5

> Green splatter/impact blobs with small radiating spark lines appear at varying positions across the frames, moving from the upper area in the top frame to the lower area in the bottom frame, indicating an explosion or collision effect that shifts location as it progresses.

## vfx_SwordVFX_v4

Visual query — upright glowing blue sword with a golden orange hilt

![Exact model input for vfx_SwordVFX_v4](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_10.jpg)

Original views · [Frame 5](../Unity%20CLI/VFXData/Frames_JPG/vfx_SwordVFX_v4__f1fcdfc87d6d/vfx_SwordVFX_v4__f1fcdfc87d6d_5_1.jpg) · [Frame 20](../Unity%20CLI/VFXData/Frames_JPG/vfx_SwordVFX_v4__f1fcdfc87d6d/vfx_SwordVFX_v4__f1fcdfc87d6d_20_1.jpg) · [Frame 30](../Unity%20CLI/VFXData/Frames_JPG/vfx_SwordVFX_v4__f1fcdfc87d6d/vfx_SwordVFX_v4__f1fcdfc87d6d_30_1.jpg) · [Frame 33](../Unity%20CLI/VFXData/Frames_JPG/vfx_SwordVFX_v4__f1fcdfc87d6d/vfx_SwordVFX_v4__f1fcdfc87d6d_33_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.288 s | 35 tokens | Caption rank 1 | Pipeline lexical rank 1

> A vertical blue sword with a gold hilt is shown. The blade is initially solid, then becomes enveloped in a swirling blue energy effect that intensifies over time.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.864 s | 41 tokens | Caption rank 1 | Pipeline lexical rank 1

> A vertical, blade-shaped object with a golden hilt is enveloped in a shimmering blue energy aura that intensifies and expands outward over time, becoming more diffuse and voluminous in later frames.

### Qwen3.5 9B Q4_K_M

1.082 s | 49 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, glowing sword with an orange hilt floats vertically, emitting wisps of blue smoke or energy that drift upward and dissipate over time. The effect remains consistent across frames, with subtle variations in the smoke's density and spread.

### Gemma 4 26B-A4B UD-Q3_K_M

0.637 s | 29 tokens | Caption rank 1 | Pipeline lexical rank 1

> A vertical, blue, glowing energy blade with jagged, lightning-like textures flickers and expands in intensity around a small golden hilt.

### Gemma 4 12B Q4_K_M

1.420 s | 49 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, flame-like energy effect emanates from a sword's blade, growing in size and intensity as it flickers and expands outward. The effect features vibrant blue and white highlights with orange and yellow sparks at the hilt.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.693 s | 52 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, glowing sword-shaped effect with a golden hilt appears, surrounded by swirling blue energy and particles that intensify and expand outward across the frames. The dominant colors are blue and gold, with the blue energy becoming more diffuse and dynamic over time.

### MiniCPM-o 4.5 Q4_K_M

1.114 s | 47 tokens | Caption rank 1 | Pipeline lexical rank 1

> A glowing blue sword with an orange hilt emits dynamic, flickering energy along its blade, intensifying and shifting in brightness across frames. The effect pulses with electric-like wisps, creating a vibrant contrast against the neutral background.

### LFM3-Omni 2B Q4_K_M

0.414 s | 70 tokens | Caption rank 1 | Pipeline lexical rank 1

> A blue, flame-like energy aura swirls around a vertical, pointed sword blade, with an orange hilt at the base. The glowing effect expands and shifts position from frame to frame, moving from the left side of the sword in the top row to the right side in the bottom row, indicating a pulsing/rotating motion.

## vfx_FireTornado_v1

Visual query — spinning column of orange fire with a circular base

![Exact model input for vfx_FireTornado_v1](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_11.jpg)

Original views · [Frame 4](../Unity%20CLI/VFXData/Frames_JPG/vfx_FireTornado_v1__3d55d269a0a0/vfx_FireTornado_v1__3d55d269a0a0_4_1.jpg) · [Frame 15](../Unity%20CLI/VFXData/Frames_JPG/vfx_FireTornado_v1__3d55d269a0a0/vfx_FireTornado_v1__3d55d269a0a0_15_1.jpg) · [Frame 30](../Unity%20CLI/VFXData/Frames_JPG/vfx_FireTornado_v1__3d55d269a0a0/vfx_FireTornado_v1__3d55d269a0a0_30_1.jpg) · [Frame 39](../Unity%20CLI/VFXData/Frames_JPG/vfx_FireTornado_v1__3d55d269a0a0/vfx_FireTornado_v1__3d55d269a0a0_39_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.164 s | 32 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of orange, white, and black particles rises from a circular base, expanding into a spherical shape before collapsing into a tall, twisting column.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.789 s | 36 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of orange, black, and white energy spirals upward from a circular base, forming a glowing orb at its apex that pulses and shifts in intensity across frames.

### Qwen3.5 9B Q4_K_M

0.898 s | 39 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling vortex of orange, black, and white forms a dynamic, twisting column that expands outward at the base while maintaining a spherical top, creating a fluid, energetic motion across the sequence.

### Gemma 4 26B-A4B UD-Q3_K_M

0.682 s | 31 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling, orange and black vortex of concentric rings expands and contracts, transitioning from a flat, disc-like shape into a vertical, spinning column.

### Gemma 4 12B Q4_K_M

1.195 s | 42 tokens | Caption rank 1 | Pipeline lexical rank 1

> A spherical object with orange and white horizontal stripes transforms into a vertically elongated, spiraling column. The object's geometry shifts from a round, floating sphere to a tall, tapering tower with swirling patterns.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.389 s | 42 tokens | Caption rank 1 | Pipeline lexical rank 1

> A swirling, tornado-like vortex of orange, black, and white stripes forms and twists upward from a circular base, with the upper portion rotating and condensing into a spherical shape that then elongates downward.

### MiniCPM-o 4.5 Q4_K_M

0.815 s | 29 tokens | Caption rank 3 | Pipeline lexical rank 2

> Orange and white swirling vortex effect, transitioning from spherical to columnar shape with dynamic motion and color blending, intensifying and elongating downward.

### LFM3-Omni 2B Q4_K_M

0.612 s | 112 tokens | token limit | Caption rank 1 | Pipeline lexical rank 1

> The effect is a swirling, vortex-like distortion: a central sphere or orb is rendered with concentric, ribbon-like bands of orange and brown, surrounded by curved, crescent-shaped arcs that radiate outward like ripples or a whirlpool. The geometry is a central circular mass with flowing, curved edges, and the motion is a continuous, spiraling swirl that appears to rotate and flow outward from the center. The dominant colors are orange, brown, and cream/white, and the swirling pattern is visible across the top row (

## vfx_DarkOil_Burst_v1

Visual query — small black splash droplets that scatter and fade

![Exact model input for vfx_DarkOil_Burst_v1](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_12.jpg)

Original views · [Frame 3](../Unity%20CLI/VFXData/Frames_JPG/vfx_DarkOil_Burst_v1__73d58d3fba53/vfx_DarkOil_Burst_v1__73d58d3fba53_3_1.jpg) · [Frame 11](../Unity%20CLI/VFXData/Frames_JPG/vfx_DarkOil_Burst_v1__73d58d3fba53/vfx_DarkOil_Burst_v1__73d58d3fba53_11_1.jpg) · [Frame 21](../Unity%20CLI/VFXData/Frames_JPG/vfx_DarkOil_Burst_v1__73d58d3fba53/vfx_DarkOil_Burst_v1__73d58d3fba53_21_1.jpg) · [Frame 31](../Unity%20CLI/VFXData/Frames_JPG/vfx_DarkOil_Burst_v1__73d58d3fba53/vfx_DarkOil_Burst_v1__73d58d3fba53_31_1.jpg)

### Qwen3.8 27B UD-Q3_K_XL

2.690 s | 44 tokens | Caption rank 7 | Pipeline lexical rank 7

> A small, dark, spiky particle burst appears in the upper-left, followed by a few scattered dark specks in the upper-right. The particles are static and do not change shape or position across the frames.

### Qwen3.6 35B-A3B UD-Q3_K_M

1.816 s | 32 tokens | Caption rank 3 | Pipeline lexical rank 3

> A dark, jagged, branching shape appears on the left, while several small, scattered dark fragments drift apart to the right against a uniform gray background.

### Qwen3.5 9B Q4_K_M

1.006 s | 44 tokens | Caption rank 4 | Pipeline lexical rank 4

> A small, dark, spiky object appears on the left side of the frame, while a cluster of scattered dark particles is visible on the right. The scene remains static with no motion or change across the frames.

### Gemma 4 26B-A4B UD-Q3_K_M

0.746 s | 37 tokens | Caption rank 5 | Pipeline lexical rank 5

> A small, dark, irregular cluster of particles appears in the upper left, briefly expands and scatters toward the right, and then dissipates into smaller, sparse dark specks.

### Gemma 4 12B Q4_K_M

1.248 s | 44 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, dark, jagged cluster of shapes appears on the left and moves toward the right, gradually breaking apart into several smaller, scattered pieces. The effect is primarily black and dark brown against a neutral gray background.

### MiniCPM-V 4.7 35B-A3B IQ3_M

4.764 s | 58 tokens | Caption rank 1 | Pipeline lexical rank 1

> A small, dark, branching structure appears on the left, while several small, dark, irregular particles scatter and disperse to the right. The effect is monochromatic, consisting of black or very dark gray elements against a neutral background, with the right-side particles showing outward motion.

### MiniCPM-o 4.5 Q4_K_M

0.686 s | 24 tokens | Caption rank 6 | Pipeline lexical rank 6

> Sparse dark particles appear and disperse against a neutral gray background, with minimal motion and no color variation across frames.

### LFM3-Omni 2B Q4_K_M

0.579 s | 106 tokens | Caption rank 6 | Pipeline lexical rank 6

> A small cluster of dark, jagged shapes (resembling a bush or tuft of foliage) appears on the left side of the upper frame, while a loose group of similar dark specks sits on the right side. These elements remain static across the frames, with the left cluster staying roughly in place and the right cluster shifting slightly in position from frame to frame, indicating minimal motion. The overall palette is dominated by muted gray and dark brown tones, with the dark shapes standing out against the flat gray background.
