# 4. Method - Stage 2: Search, Ranking, and Adaptation

## 4.1 Query modes

The system supports three practical query modes:

1. Text-only query: user provides natural language intent.
2. Text plus kinematic controls: user adds shape/motion/duration constraints.
3. Iterative refinement: user selects a returned item and requests more-like-this behavior.

These modes are unified into a query representation containing semantic input, optional kinematic input, and weighting coefficients.

## 4.2 Ranking objective

The conceptual retrieval score is a weighted combination:

$$
D = w_s D_s + w_k D_k, \quad w_s + w_k = 1
$$

where:
- $D_s$ is semantic distance,
- $D_k$ is kinematic distance.

Lower score indicates better match.

## 4.3 Semantic branch in current backend

When query text is supplied, the translator module maps text to kinematic JSON using an LLM prompt template. If semantic query embedding is not provided by the caller, current engine behavior initializes a neutral zero vector for semantic input.

Implication:
- kinematic matching is active for text queries,
- semantic branch is structurally present but currently limited unless explicit query embedding is passed.

This is a key implementation note for evaluation design.

## 4.4 Kinematic distance in current backend

For each query component, the engine greedily matches against unmatched database components and computes:

1. Trail distance: mean stepwise Euclidean distance over 8 trail steps.
2. Color distance: mean circular hue difference.
3. Shape mismatch penalty.

Component distance is:

$$
D_{comp} = 0.5 D_{trail} + 0.3 D_{color} + 0.2 D_{shape}
$$

Global kinematic distance combines component and duration terms:

$$
D_k = 0.3 D_{dur} + 0.7 \overline{D}_{comp}
$$

with duration penalty:

$$
D_{dur} = 1 - \exp\left(-0.5\frac{|t_q - t_e|}{t_q + \epsilon}\right)
$$

## 4.5 Adaptation step

After retrieval, an adaptation prompt can request parameter-level edits to better align with user intent. Suggested changes target existing parameter surfaces (for example startColor, startSpeed, lifetime, emission rate) rather than structural graph edits.

This supports a retrieval-plus-adjust workflow that is more feasible for production than full procedural generation.

## 4.6 Planned normalization and extended search logic

Design notes include Z-score normalization for balancing semantic and kinematic scales, additional motion templates, and richer query expansion. These are consistent next steps to make user-facing weight controls more interpretable across datasets.
