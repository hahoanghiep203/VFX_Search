# Gemma 4 12B precision retest

The earlier Q4_K_M result is the control. The Gemma variants use the same instruction-tuned
checkpoint revision and F16 image projector. All runs use the same 12 unlabeled four-frame
contact sheets, caption prompt, 4,096-token context, and llama.cpp b12521 Vulkan runtime.
Hybrid search uses the existing 30% BM25 and 70% kinematic configuration.

[Original benchmark](VLM_PIPELINE_BENCHMARK.md) · [Input images](../Unity%20CLI/VFXData/VLMBenchmark/overview.jpg) · [Per-query rankings](../Unity%20CLI/VFXData/VLMBenchmark/precision-summary.json) · [HTTP checks](../Unity%20CLI/VFXData/VLMBenchmark/precision-http-smoke.json)

| Model | Caption-only top 1 | Hybrid top 1 / top 3 | Median warm caption | Median output tokens | Peak GPU | Placement |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Gemma 4 12B Q4_K_M](../Unity%20CLI/VFXData/VLMBenchmark/gemma12.json) | 8/12 | 9/12 · 12/12 | 1.220 s | 40.5 | 9,200 MiB | Full GPU offload requested |
| [Gemma 4 12B Q8_0](../Unity%20CLI/VFXData/VLMBenchmark/gemma12q8.json) | 9/12 | 11/12 · 11/12 | 1.761 s | 42.5 | 14,309 MiB | Full GPU offload requested |
| [Gemma 4 12B BF16](../Unity%20CLI/VFXData/VLMBenchmark/gemma12bf16.json) | 10/12 | 10/12 · 11/12 | 22.624 s | 42 | 14,316 MiB | CPU + GPU, auto-fit |
| [Qwen3.5 4B BF16](../Unity%20CLI/VFXData/VLMBenchmark/qwen35_4bbf16.json) | 7/12 | 8/12 · 11/12 | 1.450 s | 46 | 10,429 MiB | Full GPU offload requested |
| [LFM3-Omni 2B BF16](../Unity%20CLI/VFXData/VLMBenchmark/lfm3bf16.json) | 6/12 | 9/12 · 11/12 | 0.879 s | 74 | 6,013 MiB | Full GPU offload requested |
| [MiniCPM-V 4.6 F16](../Unity%20CLI/VFXData/VLMBenchmark/minicpm46f16.json) | 5/12 | 9/12 · 11/12 | 0.531 s | 49 | 4,286 MiB | Full GPU offload requested |

Warm timings omit the first image request. Peak GPU usage includes desktop allocations.
The BF16 run used automatic layer placement because the weight file exceeds the card's VRAM.
The other runs requested all model layers on GPU. The retrieval sample covers 12 chosen effects.
Dense embeddings, audio, and native video are outside this comparison.

The BF16 Gemma main GGUF is about 22.2 GiB. The Q8_0 main GGUF is about 11.8 GiB.
[Gemma model card](https://huggingface.co/google/gemma-4-12B-it) · [Checkpoint files](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606)

## Gemma captions by effect

### FX_Fireball

![Exact input for FX_Fireball](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_01.jpg)

**Gemma 4 12B Q4_K_M** · 17.432 s · 36 tokens

> A glowing orange and yellow sphere moves from left to right, trailing a streak of sparks and light. The sphere maintains its shape and color while its position shifts across the frame.

**Gemma 4 12B Q8_0** · 13.986 s · 42 tokens

> A glowing orange and red sphere moves from left to right, trailing a streaking tail of sparks and fire. The sphere maintains its shape while the trail extends and shifts slightly in orientation across the four frames.

**Gemma 4 12B BF16** · 42.286 s · 43 tokens

> A small, glowing orange and red sphere moves from left to right, trailing a streaking tail of sparks and light. The sphere maintains its shape while the trail extends and shifts slightly in orientation as it travels.

### FX_Green_Hit

![Exact input for FX_Green_Hit](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_02.jpg)

**Gemma 4 12B Q4_K_M** · 1.232 s · 39 tokens

> A small, glowing orange and yellow star-shaped spark appears in the center and expands outward while rotating clockwise. It transitions from a concentrated point into a larger, more diffuse burst of light.

**Gemma 4 12B Q8_0** · 1.413 s · 33 tokens

> A small, glowing yellow and orange orb with a radiating spike-like tail appears in the center, expanding and intensifying in brightness as it moves toward the right.

**Gemma 4 12B BF16** · 18.674 s · 33 tokens

> A small, glowing yellow and orange orb with a radiating spike-like tail appears in the center, expanding and intensifying in brightness as it moves toward the right.

### vfx_ArcanePortal_v1_purple

![Exact input for vfx_ArcanePortal_v1_purple](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_03.jpg)

**Gemma 4 12B Q4_K_M** · 1.220 s · 40 tokens

> A glowing white and purple energy effect spirals upward in a cylindrical shape, expanding and swirling outward as it rises. The effect transitions from a concentrated core to a wider, more diffuse ring of light.

**Gemma 4 12B Q8_0** · 1.624 s · 39 tokens

> A glowing white and purple energy vortex spirals upward and expands outward in a swirling, circular motion. The effect transitions from a tight, concentrated coil to a wider, more diffuse ring of light.

**Gemma 4 12B BF16** · 21.563 s · 39 tokens

> A glowing white and purple energy vortex spirals upward and expands outward in a swirling, circular motion. The effect transitions from a tight, concentrated coil to a wider, more diffuse ring of light.

### vfx_ArcanePortal_v8_Green

![Exact input for vfx_ArcanePortal_v8_Green](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_04.jpg)

**Gemma 4 12B Q4_K_M** · 1.041 s · 32 tokens

> A glowing green and white circular ripple expands outward from a central point, with the concentric rings becoming wider and more distorted as they move away from the center.

**Gemma 4 12B Q8_0** · 1.910 s · 47 tokens

> A glowing green and yellow liquid ripples outward in concentric circles from a central point, creating a swirling, fluid motion. The effect expands and intensifies in brightness as it moves from the top-left frame to the bottom-right.

**Gemma 4 12B BF16** · 25.786 s · 47 tokens

> A glowing green and yellow liquid ripples outward in concentric circles from a central point, creating a swirling, fluid motion. The effect expands and intensifies in brightness as it moves from the top-left frame to the bottom-right.

### vfxgraph_LightningStrike07_blue

![Exact input for vfxgraph_LightningStrike07_blue](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_05.jpg)

**Gemma 4 12B Q4_K_M** · 1.361 s · 49 tokens

> A blue, glowing geometric cluster of shards and lines appears and expands, with a white, jagged lightning-like bolt striking into its center. The effect transitions from a concentrated point of light into a larger, more dispersed collection of blue fragments.

**Gemma 4 12B Q8_0** · 1.769 s · 43 tokens

> A glowing blue and white geometric cluster of shards and lines appears, with a thin white line descending from above to strike and illuminate the center. The cluster expands and pulses with light as it reacts to the impact.

**Gemma 4 12B BF16** · 24.580 s · 45 tokens

> A glowing blue and white geometric cluster of shards and lines appears, with a thin white line descending to strike the center. The cluster expands and pulses with a bright white core before fading into a smaller, more dispersed shape.

### Shield01_Orange

![Exact input for Shield01_Orange](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_06.jpg)

**Gemma 4 12B Q4_K_M** · 1.195 s · 41 tokens

> A spherical, geodesic-patterned object with red, blue, and grey facets moves horizontally from the right to the left across the frame. The sphere maintains its shape and color while shifting its position.

**Gemma 4 12B Q8_0** · 1.644 s · 40 tokens

> A spherical, geodesic dome-like object with a multi-colored, faceted surface moves horizontally from right to left across the frame. The object maintains its shape and color pattern while shifting its position.

**Gemma 4 12B BF16** · 22.171 s · 40 tokens

> A spherical, geodesic dome-like object with a multi-colored, faceted surface moves horizontally from right to left across the frame. The object maintains its shape and color pattern while shifting its position.

### vfx_TsunamiWave_v2_blue

![Exact input for vfx_TsunamiWave_v2_blue](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_07.jpg)

**Gemma 4 12B Q4_K_M** · 0.976 s · 30 tokens

> A blue, wireframe-like geometric shape appears to move and rotate, shrinking and fragmenting into smaller pieces as it progresses through the sequence.

**Gemma 4 12B Q8_0** · 1.346 s · 31 tokens

> A blue, glowing, organic-shaped cluster of particles moves from the left to the right, shrinking and dissipating into smaller fragments as it travels.

**Gemma 4 12B BF16** · 16.860 s · 29 tokens

> A blue, glowing, organic-shaped cluster of particles moves from left to right, shrinking and dissipating into smaller fragments as it travels.

### vfxgraph_StylizedSmoke_v1.6

![Exact input for vfxgraph_StylizedSmoke_v1.6](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_08.jpg)

**Gemma 4 12B Q4_K_M** · 1.067 s · 34 tokens

> A dark, irregular, smoky mass with jagged edges moves diagonally downward and to the right, transitioning from a solid black shape into a more dispersed, translucent gray form.

**Gemma 4 12B Q8_0** · 1.834 s · 45 tokens

> A dark, irregular, cloud-like mass of smoke or debris moves from the right to the left, expanding and becoming more translucent as it travels. The effect is primarily black and dark gray with some lighter gray highlights.

**Gemma 4 12B BF16** · 24.469 s · 45 tokens

> A dark, irregular, cloud-like mass of smoke or debris moves from the right to the left, expanding and becoming more translucent as it travels. The effect is primarily black and dark gray with some lighter gray highlights.

### vfx_MeteorRain_v4

![Exact input for vfx_MeteorRain_v4](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_09.jpg)

**Gemma 4 12B Q4_K_M** · 1.366 s · 47 tokens

> Green and yellow particles burst outward from a central point, expanding and dissipating as they move across the surface. The effect transitions from a concentrated cluster of bright green and yellow sparks into a wider, more dispersed spray of green fragments.

**Gemma 4 12B Q8_0** · 1.761 s · 43 tokens

> Green, star-shaped splashes and thin yellow streaks appear and expand outward from points on the ground. The effects grow in size and intensity as they move from the top-left to the bottom-right panels.

**Gemma 4 12B BF16** · 14.932 s · 25 tokens

> Green, star-shaped particles and thin yellow streaks burst outward from a central point, expanding and dissipating over time.

### vfx_SwordVFX_v4

![Exact input for vfx_SwordVFX_v4](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_10.jpg)

**Gemma 4 12B Q4_K_M** · 1.420 s · 49 tokens

> A blue, flame-like energy effect emanates from a sword's blade, growing in size and intensity as it flickers and expands outward. The effect features vibrant blue and white highlights with orange and yellow sparks at the hilt.

**Gemma 4 12B Q8_0** · 1.571 s · 38 tokens

> A glowing blue sword with orange accents emits a flickering, flame-like aura that grows in size and intensity as it moves from a steady state to a large, turbulent burst of energy.

**Gemma 4 12B BF16** · 27.753 s · 52 tokens

> A blue, flame-like energy effect erupts from the blade of a sword, growing in size and intensity as it flickers and expands upward. The effect transitions from a thin, sharp point to a large, jagged plume of blue and white light.

### vfx_FireTornado_v1

![Exact input for vfx_FireTornado_v1](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_11.jpg)

**Gemma 4 12B Q4_K_M** · 1.195 s · 42 tokens

> A spherical object with orange and white horizontal stripes transforms into a vertically elongated, spiraling column. The object's geometry shifts from a round, floating sphere to a tall, tapering tower with swirling patterns.

**Gemma 4 12B Q8_0** · 1.814 s · 45 tokens

> A spherical object with orange and yellow horizontal bands transforms into a vertically elongated, spiraling column. The geometry shifts from a rounded dome to a tapered, twisting pillar while maintaining its orange, yellow, and white color scheme.

**Gemma 4 12B BF16** · 22.624 s · 41 tokens

> A spherical object with orange and yellow horizontal bands transforms into a vertically elongated, spiraling column with black and orange stripes. The geometry shifts from a rounded, layered sphere to a tapered, twisting pillar.

### vfx_DarkOil_Burst_v1

![Exact input for vfx_DarkOil_Burst_v1](../Unity%20CLI/VFXData/VLMBenchmark/input/sample_12.jpg)

**Gemma 4 12B Q4_K_M** · 1.248 s · 44 tokens

> A small, dark, jagged cluster of shapes appears on the left and moves toward the right, gradually breaking apart into several smaller, scattered pieces. The effect is primarily black and dark brown against a neutral gray background.

**Gemma 4 12B Q8_0** · 1.808 s · 45 tokens

> A small, dark, organic-shaped cluster of particles appears on the left and moves toward the right, breaking apart into several smaller, scattered pieces. The effect is primarily black and dark brown against a neutral gray background.

**Gemma 4 12B BF16** · 23.825 s · 44 tokens

> A small, dark, organic-shaped cluster of particles appears on the left and moves toward the right, breaking apart into several smaller, scattered fragments. The effect is primarily black and dark brown against a neutral background.
