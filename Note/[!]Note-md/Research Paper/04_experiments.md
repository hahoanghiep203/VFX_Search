# §4 Experiments and Results

## 4.1 Evaluation setup

Weight pairs tested: $(w_S, w_K) \in \{(1.0, 0.0), (0.7, 0.3), (0.5, 0.5), (0.3, 0.7), (0.0, 1.0)\}$

Three benchmark groups:
1. **Query10** — Baseline-10, Extended-10, Noisy-10
2. **Full22** — 22 ID-based queries
3. **Top5 intent-weight** — 5 intents × 5 weights

**Environment**: Unity Editor 2022.3.62f3, Python 3.13.3 (virtualenv at `.venv`).

**Metrics**: Hit@1, Hit@3, MRR@5 under strict + relaxed target sets; avg top-1 score; avg top-1 distance.

**Repeats**: Query10 suites × 10 per weight (500 runs per suite); Full22 × 20 per weight (2200 runs total).

---

## 4.2 Query10 benchmark

| Suite | Runs | Duration (s) | Best Avg Score | Best Relaxed@1 | Strict@1 at w_S=1 | Strict MRR@5 at w_S=1 |
|-------|-----:|-------------:|----------------|----------------|-------------------:|-----------------------:|
| Baseline-10 | 500 | 431.61 | 0.6791 @ (1.0, 0.0) | 1.0000 @ (1.0, 0.0) | 0.9000 | 0.9500 |
| Extended-10 | 500 | 371.79 | 0.6896 @ (1.0, 0.0) | 0.9000 @ (1.0, 0.0) | 0.7000 | 0.7700 |
| Noisy-10    | 500 | 392.25 | 0.5754 @ (1.0, 0.0) | 1.0000 @ (0.7, 0.3) | 0.7000 | 0.7833 |

**Findings**
- Baseline and Extended: **semantic-only wins** on both avg score and relaxed Hit@1.
- Noisy: semantic-only still best on avg score, but best Relaxed@1 **shifts to (0.7, 0.3)** — a robustness signal that a moderate kinematic component helps under noisy phrasing.

---

## 4.3 Full22 benchmark

| w_S | w_K | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed MRR@5 |
|----:|----:|----------:|---------:|---------:|---------:|-------------:|----------:|--------------:|
| 1.0 | 0.0 | 0.6026 | 0.3974 | **0.9545** | **0.9545** | **0.9659** | **0.9545** | **0.9659** |
| 0.7 | 0.3 | 0.5917 | 0.4083 | 0.9091 | **0.9545** | 0.9318 | 0.9091 | 0.9318 |
| 0.5 | 0.5 | 0.5893 | **0.4107** | 0.5909 | 0.8636 | 0.7455 | 0.5909 | 0.7455 |
| 0.3 | 0.7 | 0.5938 | 0.4062 | 0.4545 | 0.7727 | 0.6023 | 0.4545 | 0.6023 |
| 0.0 | 1.0 | **0.6069** | 0.3931 | 0.1818 | 0.5000 | 0.3561 | 0.1818 | 0.3561 |

**Key pattern — score-vs-rank divergence**:
- Highest avg score: kinematic-only (0.6069 at (0.0, 1.0))
- Best Strict + Relaxed Hit@1: semantic-only (**0.9545 at (1.0, 0.0)**)
- Rank quality degrades substantially as $w_K$ increases.

Consistent with prior findings that score optimization and rank quality can diverge under different fusion choices (Cormack '09).

---

## 4.4 Top5 intent-weight study and runtime

Five intents: **Fire Projectile, Blue Shield Defense, Electric Beam, Earth Eruption, Arcane Portal** — across all five weight settings (25 runs total).

### Qualitative
- Semantic-heavy settings better preserve textual intent labels.
- Kinematic-heavy settings promote motion-similar but semantically shifted candidates for several intents.

### Timing (Google AI Studio / `gemma-4-31b-it`)

| w_S | w_K | Runs | Trans (s) | Search (s) | Total (s) |
|----:|----:|-----:|----------:|-----------:|----------:|
| 1.0 | 0.0 | 5 | 2.1679 | 0.0091 | 2.1770 |
| 0.7 | 0.3 | 5 | 2.1679 | **0.0081** | **2.1760** |
| 0.5 | 0.5 | 5 | 2.1679 | 0.0083 | 2.1762 |
| 0.3 | 0.7 | 5 | 2.1679 | 0.0086 | 2.1764 |
| 0.0 | 1.0 | 5 | 2.1679 | 0.0083 | 2.1761 |

**Takeaway**: translate dominates (2.1679 s avg), search averages 0.0085 s, total ≈ 2.1763 s. Retrieval is **> 2 orders of magnitude faster** than the translation call that precedes it.

Appendix has retrieval-result figures for Fireball / Electric Beam / Portal at (1.0, 0.0).

---

## 4.5 Interpreting the numbers

Results should be read as **lower bounds, not performance ceilings**:

- Hashed SHA-256 semantic projection measures **surface-token overlap, not meaning** → dominance of (1.0, 0.0) reflects *vocabulary consistency between vision-LLM output and query set*, not robust synonym handling.
- Collapse at (0.0, 1.0) is driven largely by **VFX Graph effects whose kinematic descriptors are empty** — Stage 1 sampler activates VFX Graph components but does not read from them.
- See [05_limitations_and_future_work.md](05_limitations_and_future_work.md) for per-channel causes and the plan to re-interpret these numbers cleanly.
