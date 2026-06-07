# Final Project Paper Plan: AI-Powered Retrieval Pipeline of Complex Visual Effects

**Target**: 80–100 A4 pages · English · HUST Word template
**Authors**: Ha Hoang Hiep & Doan Nguyen Nam (equal contribution)
**Supervisor**: Nguyen Dinh Van
**Deadline**: ~June 17, 2026 (2 weeks from now)

---

## Current State of Materials

| Existing Material | Status | Estimated Thesis Pages |
|---|---|:---:|
| [v001.tex](file:///e:/Docs/Unity/VFX_Search/Papers/LaTex%20Files/v001-JST/v001.tex) (JST paper, ~15 journal pages) | Complete | ~30–35 when expanded to A4 |
| [Research Paper notes](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper) (9 markdown files) | Complete | Source material, richer than paper |
| Unity CLI implementation | Complete | Can extract code snippets |
| Search BE (Python backend) | Complete | Can extract code snippets |
| Survey website | Complete | Screenshots available |
| Benchmark artifacts (Full44 + Oracle K) | Complete | Tables ready |
| Figures (4 in v001-JST) | Partial | Need ~20 more |

> [!IMPORTANT]
> With a 2-week deadline, the strategy is: **adapt and expand existing content first, write new chapters second, polish last.** Don't try to write perfectly — write quickly, then fix.

---

## Chapter Structure & Page Targets

| Ch | Title | Pages | Who | Priority | Source |
|:---:|---|:---:|:---:|:---:|---|
| — | Front matter (cover, abstract, ToC, etc.) | 6–8 | Both | P3 (last) | Template |
| 1 | Introduction | 8–10 | Hiệp | P1 | §1 notes + v001.tex |
| 2 | Theoretical Background | 12–16 | Nam | P2 | **Mostly new** |
| 3 | Related Work | 6–8 | Hiệp | P1 | §2 notes + v001.tex |
| 4 | System Design & Methodology | 16–20 | Both | P1 | §3 notes + v001.tex |
| 5 | Implementation | 10–12 | Nam | P2 | **New** — from code |
| 6 | Experiments & Results | 10–12 | Hiệp | P1 | §4 notes + benchmarks |
| 7 | Discussion & Limitations & Future Work | 5–7 | Nam | P2 | §5 notes |
| 8 | Conclusion | 2–3 | Both | P3 | §6 notes |
| — | References | 2–3 | Both | P3 | refs.bib |
| — | Appendices | 5–8 | Both | P3 | Data/screenshots |
| | **Total** | **~82–107** | | | |

---

## 2-Week Sprint Schedule

### Week 1: Core Content (Days 1–7)

| Day | Date | Nam writes | Hiệp writes | Evening sync |
|:---:|:---:|---|---|---|
| **1** | Jun 4 | Set up Word template, front matter skeleton | Ch 1.1–1.2: Background & Problem Statement | Share template |
| **2** | Jun 5 | Ch 2.1–2.2: VFX in engines + IR fundamentals | Ch 1.3–1.5: Objectives, Scope, Structure | — |
| **3** | Jun 6 | Ch 2.3–2.4: LLMs/Embeddings + Kinematics theory | Ch 3: Related Work (full chapter) | Review Ch 1 + 3 |
| **4** | Jun 7 | Ch 2.5: Design Space Exploration | Ch 4.1–4.2: Architecture + Black-box simulation | — |
| **5** | Jun 8 | Ch 4.3: Semantic Representation S | Ch 4.4: Kinematic Representation K | Review Ch 2 + 4 (partial) |
| **6** | Jun 9 | Ch 4.5–4.6: Query processing + Fusion | Ch 6.1–6.3: Setup + Full44 + Query10 results | — |
| **7** | Jun 10 | Ch 5.1–5.2: Dev environment + Unity CLI | Ch 6.4–6.6: Comparisons + Qualitative + Runtime | **Week 1 review** |

### Week 2: Remaining Content + Polish (Days 8–14)

| Day | Date | Nam writes | Hiệp writes | Evening sync |
|:---:|:---:|---|---|---|
| **8** | Jun 11 | Ch 5.3–5.4: Search BE + Survey website | Ch 4.7: LLM Adaptation section | — |
| **9** | Jun 12 | Ch 5.5: Benchmark infrastructure | Ch 6.7: Survey section (brief, note "pending") | Review Ch 5 + 6 |
| **10** | Jun 13 | Ch 7: Discussion + Limitations + Future Work | Create all figures + diagrams | — |
| **11** | Jun 14 | Appendices A–D | Ch 8: Conclusion | — |
| **12** | Jun 15 | References cleanup, list of figures/tables | Front matter: Abstract, Acknowledgments, Abbreviations | Full draft review |
| **13** | Jun 16 | Formatting pass: fonts, margins, headers, page numbers | Cross-read each other's chapters, fix inconsistencies | — |
| **14** | Jun 17 | Final proofread | Final proofread | **Submit** |

---

## Chapter-by-Chapter Content Guide

---

### Front Matter (6–8 pages)

Use the HUST Word template for formatting. Contents:

- [ ] Cover page (university logo, title, authors, supervisor, year)
- [ ] Abstract (~1 page) — adapt from [00_overview.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/00_overview.md) abstract
- [ ] Acknowledgments (~0.5 page)
- [ ] Table of Contents (auto-generated)
- [ ] List of Figures (~1 page, auto-generated)
- [ ] List of Tables (~0.5 page, auto-generated)
- [ ] List of Abbreviations: VFX, LLM, VLM, HSVA, MRR, PCA, GPU, API, JSON, CLIP, NLP, IR, S, K, etc.

---

### Chapter 1: Introduction (8–10 pages) — **Hiệp**

**Source**: [01_introduction.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/01_introduction.md) + [v001.tex §1](file:///e:/Docs/Unity/VFX_Search/Papers/LaTex%20Files/v001-JST/v001.tex#L92-L127)

**1.1 Background and Motivation (3–4 pages)**
- VFX role in games/films/interactive media — give real-world examples
- The VFX production workflow: how artists create and select effects in Unity
- The parameter complexity problem — hundreds of interdependent parameters
- Quote example: *"a slow blue healing circle that expands gently from the ground"* → requires expert knowledge
- The marketplace problem: thousands of effects, manual browsing doesn't scale
- Cryptic names (`FX_01b`) and misleading names (two different "fireballs")

**1.2 Problem Statement (1–2 pages)**
- Formal: given library $V = \{v_i\}_{i=1}^N$ of opaque VFX assets and natural-language query $q$, return ranked list
- Two orthogonal dimensions: Semantic similarity $S$ vs. Kinematic similarity $K$
- Why text-only conflates them (fire spiral ≈ ice spiral kinematically, fireball ≈ fire ring semantically)

**1.3 Research Objectives (1 page)**
1. Design a black-box VFX data extraction pipeline
2. Build dual S+K representations
3. Implement and benchmark multimodal weighted fusion search
4. Evaluate through automated metrics

**1.4 Scope and Constraints (0.5 page)**
- Unity engine, 44-effect dataset, retrieval (not generation), prototype-scale

**1.5 Thesis Structure (0.5 page)**
- One paragraph per chapter

**Figures**: 
- Fig 1.1: VFX examples in games (2–3 screenshots)
- Fig 1.2: Unity particle system parameters (screenshot showing complexity)
- Fig 1.3: S vs K independence diagram (fire spiral/ice spiral, fireball/fire ring)

---

### Chapter 2: Theoretical Background (12–16 pages) — **Nam**

> [!IMPORTANT]
> This chapter is **entirely new**. Not in the JST paper. Write it as textbook-style explanations of the technologies your system uses.

**2.1 Visual Effects in Real-Time Engines (2–3 pages)**
- History: Reeves 1983 particle systems → modern engines
- Unity Particle System (Shuriken): emitters, lifetime, speed, force, sub-emitters, renderer
- Unity VFX Graph: node-based GPU simulation (brief, since your system doesn't fully capture it)
- Prefab structure: what a Unity prefab contains

**2.2 Information Retrieval Fundamentals (2–3 pages)**
- The retrieval problem: query → ranked document list
- Sparse retrieval (TF-IDF, BM25) vs. dense retrieval (embeddings)
- Evaluation metrics explained: Precision@k, Hit@k, MRR@k, nDCG
- Score fusion: early vs. late fusion, weighted linear combination

**2.3 Large Language Models and Text Embeddings (3–4 pages)**
- Transformer architecture: attention mechanism (brief, cite Vaswani 2017)
- Text embedding models: from word2vec → sentence transformers → modern models
- Cosine similarity: formula, geometric meaning, range [0, 1]
- Qwen3 Embedding: architecture summary, 2560-dimensional vectors

**2.4 Vision-Language Models (2–3 pages)**
- What VLMs do: process image + text together
- CLIP: contrastive learning, image-text alignment
- Gemma 4 family (Google DeepMind 2026): multimodal, frame sequence understanding, E4B config
- Why VLM descriptions > direct image embeddings for temporal VFX

**2.5 Kinematic Analysis for VFX (2–3 pages)**
- What kinematics means for particle effects: position, velocity, trajectory over time
- Center-of-mass tracking for particle clouds
- Color representation: RGB → HSV/HSVA conversion, why HSV is better for perception
- Distance metrics: Euclidean (trails), Jaccard (tag sets), cosine (embeddings)
- PCA for symmetry axis detection

**Figures**:
- Fig 2.1: Unity Particle System module diagram
- Fig 2.2: Dense retrieval pipeline (query → embed → compare → rank)
- Fig 2.3: Transformer attention diagram (simple version)
- Fig 2.4: Cosine similarity geometric illustration
- Fig 2.5: VLM processing: image + text → output
- Fig 2.6: HSV color space cylinder

**Tables**:
- Table 2.1: Retrieval evaluation metrics definitions
- Table 2.2: VFX systems comparison (Unity Shuriken / VFX Graph / Unreal Niagara)

---

### Chapter 3: Related Work (6–8 pages) — **Hiệp**

**Source**: [02_related_work.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/02_related_work.md) + [v001.tex §2](file:///e:/Docs/Unity/VFX_Search/Papers/LaTex%20Files/v001-JST/v001.tex#L130-L161)

**3.1 Design Space Exploration (2–3 pages)**
- Design Galleries (Marks 1997): detailed description + relation to this work
- Sequential Gallery (Koyama 2020): Bayesian optimization approach
- Design Adjectives (Shimizu 2020): GP models, closest framing — **compare in detail**
- Luminate (Suh 2024): LLM-based design exploration

**3.2 Vision-Language Models for Content Description (1–2 pages)**
- CLIP and contrastive learning
- Video-language advances
- How this work extends CLIP: VLM → text → embedding (richer than direct visual embedding)

**3.3 VFX Authoring and Retrieval (2–3 pages)**
- Reeves 1983 → modern complexity
- Motion retrieval from related domains
- **KinemaFX (Zhang 2025)**: detailed analysis + 3 key differences

**3.4 Research Gap Summary (0.5 page)**
- What no existing work covers → your contribution

**Figures**:
- Fig 3.1: KinemaFX vs. this pipeline (side-by-side comparison diagram)

**Tables**:
- Table 3.1: Comparison of related approaches (rows: works, columns: black-box?, dual-repr?, weight control?, VLM?, engine-portable?)

---

### Chapter 4: System Design & Methodology (16–20 pages) — **Both**

**Source**: [03_methodology.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/03_methodology.md), [03b_methodology_figure1_blocks.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/03b_methodology_figure1_blocks.md), [v001.tex §3](file:///e:/Docs/Unity/VFX_Search/Papers/LaTex%20Files/v001-JST/v001.tex#L163-L301)

> [!TIP]
> This is your richest chapter. The 03b note file has block-by-block explanations that are thesis-ready. Adapt them.

**4.1 System Architecture Overview (2–3 pages)** — Nam
- Pipeline diagram (Figure 1 from paper, expanded)
- Offline path: prefab → simulate → capture → describe → embed → store
- Online path: query → embed → translate K → compute distances → fuse → rank
- Component map: Unity CLI / Search BE / Survey WS

**4.2 Black-Box Simulation and Data Acquisition (3–4 pages)** — Hiệp
- Core insight: opaque simulatable objects, not structured data
- Why parsing fails: compiled shaders, VFX Graph, version-locked assets
- Sampling: instantiate, normalize scale (4 world units), time steps $t_k = \frac{T}{N}(k+0.5)$
- Multi-view capture: 8 cameras × 40 steps = 320 frames/effect
- Frame cleaning: no-VFX reference comparison
- Per-component observable state: $(p_n, c_n, s_n)$
- Three properties: schema-independent, source-agnostic, engine-portable

**4.3 Semantic Representation S (2–3 pages)** — Nam
- Path: frames → contact sheets → VLM (gemma4:e4b) → text → Qwen3 embedding → $S_i$
- Description content: color, material, motion, intent
- Cosine distance: $d_S(i,q) = \frac{1}{2}(1 - \cos(S_i, S_q))$

**4.4 Kinematic Representation K (3–4 pages)** — Hiệp
- Per-component: trajectory, color history, shape label, role, weight, count curve
- Formula: $K_i = \{\text{duration}, \{c_j\}_{j=1}^{M_i}\}$
- Behavior tags: color, motion, speed, type
- Component distance: $D_{\text{comp}} = 0.5 D_{\text{trail}} + 0.3 D_{\text{color}} + 0.2 D_{\text{shape}}$
- Aggregate: $d_K(i,q) = 0.20 D_{\text{dur}} + 0.45 D_{\text{compTerm}} + 0.35 D_{\text{tag}}$
- JSON example of a normalized K record

**4.5 Query Processing (2–3 pages)** — Nam
- Query semantic embedding (same model as database)
- K-menu query interface: users provide structured fields instead of free text for K
  - Tags level: high-level faceted tags (type, element, motion, shape, color, speed)
  - Core level: tags + major fields (shape, role, duration, speed, motion, color)
  - Full level: core + count curve and component count
- Why K-menu is more reliable than automatic text-to-K generation
- Menu-to-query-K conversion in the search engine

**4.6 Score Fusion (1–2 pages)** — Both
- $\text{score}(i|q) = w_S^{\text{eff}} d_S(i,q) + w_K^{\text{eff}} d_K(i,q)$
- Channel-availability normalization
- Weight settings: (1.0,0.0) through (0.0,1.0)

**4.7 LLM-Based Adaptation Roadmap (1–2 pages)** — Hiệp
- Intent gap: $\Delta K = K_q - K_{v^*}$
- Edit brief → LLM → parameter recommendations
- Status: designed, not yet active

**Figures**:
- Fig 4.1: Complete pipeline architecture (offline + online) — **main diagram**
- Fig 4.2: Black-box vs. prefab-parsing comparison
- Fig 4.3: Time step sampling with mid-interval offset diagram
- Fig 4.4: 8-viewpoint camera orbit illustration
- Fig 4.5: Example contact sheet for one effect
- Fig 4.6: Semantic path flow diagram
- Fig 4.7: Kinematic extraction flow diagram
- Fig 4.8: Example normalized K JSON (formatted)
- Fig 4.9: Component matching illustration
- Fig 4.10: Weighted fusion concept diagram

**Tables**:
- Table 4.1: Normalized K schema fields
- Table 4.2: Behavior tag vocabulary
- Table 4.3: Distance formula weights

---

### Chapter 5: Implementation (10–12 pages) — **Nam**

> [!IMPORTANT]
> This is **new content** — walk through the actual codebase. Include annotated code snippets (not full dumps).

**5.1 Development Environment (1–2 pages)**
- Unity 2022.3.62f3, Python 3.13.3, Ollama (local), Google AI Studio (online)
- Project structure diagram: VFX_Search/ → Unity CLI/ + Search BE/ + Servey WS/ + Papers/

**5.2 Unity CLI — VFX Extraction Module (3–4 pages)**
- [VFXAnalyzer.cs](file:///e:/Docs/Unity/VFX_Search/Unity%20CLI/Assets/Editor/VFXAnalyzer.cs): key methods, annotated snippets
- Prefab discovery → instantiation → simulation → sampling → frame rendering → JSON output
- VFXData directory structure: Frames/, MultiK/, ContactSheets/
- Key code snippets: `GetComponentsInChildren<ParticleSystem>()`, time stepping, camera orbit setup

**5.3 Search BE — Python Backend (3–4 pages)**
- [convert_be.py](file:///e:/Docs/Unity/VFX_Search/Search%20BE/convert_be.py): raw MultiK → normalized K
- [engine.py](file:///e:/Docs/Unity/VFX_Search/Search%20BE/engine.py): search core — load database, compute distances, rank
- [translator.py](file:///e:/Docs/Unity/VFX_Search/Search%20BE/translator.py): query → $K_q$ (heuristic + LLM)
- [embedder.py](file:///e:/Docs/Unity/VFX_Search/Search%20BE/embedder.py): Ollama embedding wrapper
- [search_server.py](file:///e:/Docs/Unity/VFX_Search/Search%20BE/search_server.py): Flask API endpoints
- Key code snippets with annotations

**5.4 Survey Website (1–2 pages)**
- [index.html](file:///e:/Docs/Unity/VFX_Search/Servey%20WS/index.html): single-page survey UI
- [server.py](file:///e:/Docs/Unity/VFX_Search/Servey%20WS/server.py): Flask + SQLite backend
- Survey flow: target → 3 systems × top-5 → select useful + rate 1–5
- Screenshots of the UI

**5.5 Benchmark System (1–2 pages)**
- [benchmark/](file:///e:/Docs/Unity/VFX_Search/Search%20BE/benchmark) structure
- Query sets: Full44 (ID-based), Query10 (3 suites), Oracle K
- Automated runner: weight sweep, repeat logic, report generation

**Figures**:
- Fig 5.1: Project directory structure tree
- Fig 5.2: System deployment diagram (Unity ↔ Python ↔ Ollama/Google AI)
- Fig 5.3: Unity Editor screenshot during extraction
- Fig 5.4: VFXData folder structure
- Fig 5.5: Search API architecture diagram
- Fig 5.6: Survey website screenshot
- Fig 5.7: Benchmark runner workflow

**Tables**:
- Table 5.1: Technology stack summary
- Table 5.2: Flask API endpoints

---

### Chapter 6: Experiments & Results (10–12 pages) — **Hiệp**

**Source**: [04_experiments.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/04_experiments.md), [04c_benchmark_result_clean1004.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/04c_benchmark_result_clean1004.md), [04b_benchmark_pipeline_figure.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/04b_benchmark_pipeline_figure.md)

**6.1 Experimental Setup (2 pages)**
- Dataset: 1,004 cleaned effects, audit process
- Query case generation: 1004 × 3 prompt levels × 3 K-menu levels = 9,036 cases
- Semantic prompt levels: simple, medium, complex
- K-menu levels: tags, core, full
- Weight settings: 5 (S-only, S70/K30, S50/K50, S30/K70, K-only)
- Total rows: 45,180 per embedding configuration
- Metrics: Strict@1, @3, MRR@5, Avg score, Avg distance
- Embedding variants: normal vs. Qwen3-Embedding-4B

**6.2 Overall Results: Normal vs Qwen (3–4 pages)**
- Main 10-row result table (normal + qwen × 5 weights)
- Best result: normal S30/K70 → Strict@1 = 0.933, Strict@3 = 0.975, MRR@5 = 0.955
- Best Qwen fused: S30/K70 → Strict@1 = 0.924, Strict@3 = 0.971, MRR@5 = 0.948
- K-only identical: Strict@1 = 0.882, Strict@3 = 0.957
- Delta comparison table (Qwen vs normal)
- Analysis: Qwen improves S-heavy settings; K dominance unaffected by embedding

**6.3 Semantic Prompt Granularity (1–2 pages)**
- S-only results by prompt level (simple/medium/complex) for both runs
- Key finding: simple prompts → near-zero retrieval; complex prompts → strong retrieval
- Qwen improves medium prompts most: Strict@1 from 0.332 to 0.493

**6.4 K-Menu Granularity (1–2 pages)**
- K-only results by menu level (tags/core/full)
- Key finding: full K-menu → Strict@1 = 0.974, Strict@3 = 1.000
- Tags-only useful but broad; core and full are highly discriminative

**6.5 Selected Fusion Results (1–2 pages)**
- Representative high-value Qwen combinations table
- Key finding: simple prompt + full K at S30/K70 → Strict@1 = 0.959
- Medium/complex + full K → near-perfect top-3 retrieval
- S and K compensate for each other

**6.6 Qualitative Results (2–3 pages)**
- 3–4 example queries with top-5 retrieval results
- Successful cases: exact target at rank 1
- Failure analysis: where S-only and K-only each struggle

**6.7 Runtime Performance (0.5–1 page)**
- Benchmark execution time for 45,180 rows
- Search latency per query

**Figures**:
- Fig 6.1: Strict@1 bar chart across weight settings (normal vs Qwen)
- Fig 6.2: MRR@5 trend line across weight settings
- Fig 6.3: Prompt granularity chart (S-only by simple/medium/complex)
- Fig 6.4: K-menu granularity chart (K-only by tags/core/full)
- Fig 6.5: S+K fusion compensation chart (simple text + full K)
- Fig 6.6–6.9: Qualitative retrieval examples (query + top-5 with previews)
- Fig 6.10: Benchmark pipeline diagram (from 04b notes)

**Tables**:
- Table 6.1: Dataset and benchmark configuration summary
- Table 6.2: Overall results (normal + Qwen × 5 weights)
- Table 6.3: Normal vs Qwen delta comparison
- Table 6.4: S-only by prompt level (both runs)
- Table 6.5: K-only by menu level
- Table 6.6: Selected high-value Qwen fusion results
- Table 6.7: Runtime performance

---

### Chapter 7: Discussion, Limitations & Future Work (5–7 pages) — **Nam**

**Source**: [05_limitations_and_future_work.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/05_limitations_and_future_work.md)

**7.1 Discussion (2 pages)**
- Why semantic dominates: rich VLM descriptions + vocabulary consistency
- K is structurally valid (oracle proves it) but query-K alignment is unsolved
- Score vs. rank divergence: structural property of weighted fusion
- Practical implications for VFX search tools

**7.2 Limitations (1.5–2 pages)**
- Incomplete kinematic capture (VFX Graph, 2s cap, coarse shape/color)
- Query-K alignment bottleneck
- Small dataset (44 effects)
- External LLM dependency
- No human evaluation completed
- Coarse weight intervals

**7.3 Future Work (1.5–2 pages)**
1. Same-model regeneration + Z-score calibration
2. Complete VFX Graph kinematic capture
3. Dataset expansion (100–200 effects)
4. Query-K calibration strategies
5. Artist-facing UI + user study
6. Cross-engine portability (Blender, Unreal)

---

### Chapter 8: Conclusion (2–3 pages) — **Both**

- Restate problem and approach
- Summary of approach: black-box, dual S+K, weighted fusion
- Key numbers: Strict@1 = 0.9545 (semantic-only), Oracle K = perfect
- Three properties: schema-independent, source-agnostic, engine-portable
- Honest assessment + broader vision

---

### References (2–3 pages)

Expand [refs.bib](file:///e:/Docs/Unity/VFX_Search/Papers/LaTex%20Files/v001-JST/refs.bib) to **25–40 references**. Convert to Word reference format. Key categories:
- Particle systems: Reeves 1983
- Design exploration: Marks 1997, Koyama 2020, Shimizu 2020, Suh 2024
- VLMs: Gemma 2026, CLIP (Radford 2021)
- VFX retrieval: KinemaFX (Zhang 2025)
- Motion retrieval: ReMoDiffuse, KinMo, WaMo
- Fundamentals: Vaswani 2017 (Transformers)
- Fusion: Cormack 2009
- Generative 3D: DreamFusion, Magic3D, Text2Live

---

### Appendices (5–8 pages)

- **Appendix A**: Full list of 44 VFX effects (ID, category, sample frame thumbnail) — 2 pages
- **Appendix B**: Complete benchmark tables at all settings — 2 pages
- **Appendix C**: Example VLM-generated descriptions (3–4 examples, full text) — 1 page
- **Appendix D**: Example normalized K JSON records (2 examples, formatted) — 1 page

---

## Author Work Division Summary

| Area | Nam | Hiệp |
|---|:---:|:---:|
| Ch 1: Introduction | | ✅ |
| Ch 2: Theoretical Background | ✅ | |
| Ch 3: Related Work | | ✅ |
| Ch 4.1, 4.3, 4.5: Architecture, S, Query | ✅ | |
| Ch 4.2, 4.4, 4.7: Black-box, K, Adaptation | | ✅ |
| Ch 4.6: Fusion | Both | Both |
| Ch 5: Implementation | ✅ | |
| Ch 6: Experiments & Results | | ✅ |
| Ch 7: Discussion & Limitations & Future Work | ✅ | |
| Ch 8: Conclusion | Both | Both |
| Front matter, references, appendices | Both | Both |
| Figures & diagrams | Both | Both |
| Final formatting & proofreading | Both | Both |

**Estimated split**: Nam ~42 pages, Hiệp ~42 pages, shared ~16 pages

---

## Practical Tips for the 2-Week Sprint

> [!WARNING]
> 2 weeks is very tight. Follow these rules to avoid falling behind:

1. **Don't polish while writing.** Write the full draft first (Days 1–11), then polish (Days 12–14). Perfection is the enemy of completion.

2. **Reuse your existing text aggressively.** Your v001.tex has ~15 journal pages of dense content. In single-column A4 format with more spacing, this expands to ~30 pages. Copy-paste and expand, don't rewrite from scratch.

3. **The research notes are gold.** Your [03b_methodology_figure1_blocks.md](file:///e:/Docs/Unity/VFX_Search/Note/Research%20Paper/03b_methodology_figure1_blocks.md) is basically thesis-ready text for Chapter 4. Adapt it.

4. **Figures fill pages fast.** A full-width figure with a 3-line caption occupies ~⅓ page. 30 figures = ~10 extra pages. Prioritize creating figures.

5. **Code snippets fill pages.** 4–5 well-annotated code blocks in Chapter 5 add 3–4 pages easily.

6. **Write Chapter 2 last if time is short.** It's the most "textbook" content and easiest to cut if you're running out of pages. But if you need pages, it's also the easiest to expand.

7. **Use Word's heading styles consistently** from Day 1 so ToC, List of Figures, and List of Tables auto-generate correctly.

---

## How I Can Help

I can help you write or draft any of these chapters. Just tell me which chapter you want to work on and I'll draft it based on your existing notes, code, and paper content. I can also:

- Generate specific figures/diagrams
- Draft code snippet explanations for Chapter 5
- Create formatted tables from your benchmark data
- Convert LaTeX content to Word-compatible text
- Proofread and improve any chapter draft
