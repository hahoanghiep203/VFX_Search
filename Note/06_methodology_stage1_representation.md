# 3. Method - Stage 1: VFX to Structured Representation

## 3.1 Overview

Stage 1 converts each Unity prefab into a structured representation:

$$
R_e = (S_e, K_e)
$$

where $e$ is one effect in the library.

Pipeline summary:
1. instantiate prefab in Unity,
2. simulate and sample particle states at fixed time steps,
3. capture rendered frames,
4. derive kinematic descriptor K,
5. derive semantic descriptor S,
6. serialize to JSON for search.

## 3.2 Black-box sampling

The method does not parse prefab YAML or internal hierarchy semantics. Instead, each effect is treated as an observable simulator.

For a sampled duration $T$ and $N=8$ time steps, sampling times are:

$$
 t_i = \frac{T}{N}(i+0.5), \quad i=0,1,\dots,N-1
$$

Using mid-interval sampling avoids empty initial frames and degenerate end states.

Outputs per sample include:
- particle positions,
- particle colors,
- particle sizes,
- optional rendered PNG frame.

## 3.3 Kinematic descriptor K

K stores shape and temporal behavior in a compact form.

### 3.3.1 Axis and origin estimation

A symmetry axis is estimated from sampled positions via PCA-style covariance analysis. The effect origin is estimated from early-snapshot centroid statistics.

### 3.3.2 Trail construction

Center trajectory is converted to stepwise deltas to produce a fixed-length trail:

$$
\Delta p_i = p_i - p_{i-1}, \quad i=1,\dots,N-1
$$

In the backend converter, this is materialized as an 8x3 vector sequence with zero-initialized first step and padded tail values when needed.

### 3.3.3 Color trail normalization

Color observations are represented in HSV space and normalized to fixed length. If RGB is present, conversion to HSV is applied before serialization.

### 3.3.4 Shape and duration

Shape labels (for example circle, sphere, cylinder) and duration are retained as coarse motion priors and temporal constraints.

## 3.4 Semantic descriptor S

Semantic description is generated from sampled rendered frames using a multimodal language model. The text description is converted to a deterministic 1536-dimensional embedding in the current implementation.

Current implementation characteristics:
- frame subsampling is evenly spaced when frame count exceeds max input,
- provider options include cloud and local APIs,
- output text is cleaned from fenced markdown wrappers,
- fallback descriptions are emitted on timeout or provider failure.

## 3.5 Data sanitation and robustness

Stage 1 JSON intake includes sanitation for malformed tokens and trailing commas. Non-standard numeric literals such as NaN and Infinity are replaced with finite defaults. If necessary, a last-resort embedding strip strategy is used to salvage otherwise parseable records.

This design is important because representation extraction may involve heterogeneous tooling and partially corrupted intermediate dumps.

## 3.6 Stage 1 output schema summary

Each converted effect stores:
- id, prefabPath, artworkName,
- S: description, embedding, rawText,
- K: duration, components, origin, axis,
- source metadata for timestamp and semantic provenance.

The resulting database can be emitted as:
- one combined JSON file with effects array, or
- per-effect files in a folder.

Both forms are accepted by the search backend.
