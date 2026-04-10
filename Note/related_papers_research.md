# Related Papers Research

## Overview

This document surveys research related to two papers:

1. **KinemaFX: A Kinematic-Driven Interactive System for Particle Effect Exploration and Customization**  
   *Yifei Zhang, Lin-Ping Yuan, Yuheng Zhao, Jielin Feng, Siming Chen*  
   UIST '25 — DOI: [10.1145/3746059.3747734](https://doi.org/10.1145/3746059.3747734) · arXiv: [2507.19782](https://arxiv.org/abs/2507.19782)

2. **Design Adjectives: A Framework for Interactive Model-Guided Exploration of Parameterized Design Spaces**  
   *Evan Shimizu, Matt Fisher, Sylvain Paris, James McCann, Kayvon Fatahalian*  
   UIST '20 — ACM Digital Library

---

## Paper Summaries

### KinemaFX (UIST 2025)
KinemaFX helps **non-expert users** create, explore, and customise particle effects for games and animation. The key challenge it tackles is bridging the gap between a user's *creative intent* (what they want an effect to look like and how it should move) and the underlying technical parameters of a particle system.

| Aspect | Detail |
|---|---|
| **Conceptual model** | Captures both *semantic features* (e.g., "explosion") and *kinematic behaviors* (trajectory, flow, velocity) |
| **User input** | Natural-language text + graphical sketches (shapes and arrowed lines for trajectories) |
| **AI backbone** | LLMs translate fuzzy intent into concrete parameters |
| **Search method** | Kinematic-driven retrieval with a distance metric covering semantic + kinematic similarity |
| **Exploration** | Implicit preference-guided iteration — the system learns preferences as the user interacts |

### Design Adjectives (UIST 2020)
Design Adjectives helps designers navigate **high-dimensional parametric design spaces** (tens to hundreds of parameters) using a machine-learned model of subjective intent called a *design adjective* (e.g., "rugged," "playful").

| Aspect | Detail |
|---|---|
| **Core concept** | A "design adjective" = a Gaussian-process model mapping aesthetic intent to parameter regions |
| **Learning** | Interactive, from a small number of user-annotated examples |
| **Exploration** | Samples the learned model to suggest new designs matching the user's concept |
| **Domains** | Parametric materials, fonts, particle systems |
| **Evaluation** | User study + professional case studies |

---

## Related Papers by Theme

---

### 1. Foundational Work — Design Space Exploration & Parameter Setting

#### 1.1 Design Galleries: A General Approach to Setting Parameters for Computer Graphics and Animation
- **Authors:** Joe Marks, Brad Andalman, Paul A. Beardsley, William T. Freeman, et al. (MERL)
- **Venue:** SIGGRAPH 1997 (Proc. 24th Annual Conf. on Computer Graphics and Interactive Techniques, pp. 389–400)
- **Summary:** The seminal paper on navigating high-dimensional parameter spaces for CG and animation. Instead of manual slider tweaking, the system automatically generates, organises, and presents a *gallery* of perceptually diverse designs produced by sampling the parameter space. Two core challenges addressed: **Dispersion** (choosing samples that cover the space) and **Arrangement** (organising results for easy browsing).
- **Applications:** Light placement, volume rendering opacity/color, particle-system animation, articulated-figure motion.
- **Relevance:** Direct conceptual ancestor of both target papers — KinemaFX adopts gallery-style exploration of effects; Design Adjectives extends the gallery concept with learned user-intent models.
- **Link:** [SIGGRAPH 1997](https://dl.acm.org/doi/10.1145/258734.258892)

---

### 2. Interactive Design Optimisation & Preference Learning

#### 2.1 Sequential Gallery for Interactive Visual Design Optimization
- **Authors:** Yuki Koyama, Issei Sato, Masataka Goto
- **Venue:** ACM Transactions on Graphics (TOG), Vol. 39(4), Article 88 — SIGGRAPH 2020
- **DOI:** [10.1145/3386569.3392444](https://doi.org/10.1145/3386569.3392444)
- **Summary:** Proposes *Sequential Plane Search*, a Bayesian optimisation algorithm that decomposes high-dimensional design optimisation into a sequence of 2-D sub-tasks. A *zoomable grid* interface lets users pick from an adaptive grid of visual options, and the algorithm learns preferences from these selections to guide the next round of suggestions.
- **Key ideas:** User-in-the-loop BO · sequential decomposition of parameter space · gallery-grid interaction
- **Relevance:** Shares the goal of making high-dimensional visual design exploration tractable through human-guided sequential search — closely related to Design Adjectives' interactive learning approach and KinemaFX's iterative exploration.
- **Project page:** [koyama.xyz/project/sequential_gallery](https://koyama.xyz/project/sequential_gallery/)

#### 2.2 BO as Assistant: Using Bayesian Optimization for Asynchronously Generating Design Suggestions
- **Authors:** Yuki Koyama
- **Venue:** UIST 2022
- **Summary:** Bayesian optimisation silently monitors a designer's slider manipulations to *implicitly* learn their design goals, then asynchronously offers suggestions. The designer retains initiative without being forced into the AI's decision loop.
- **Key ideas:** Implicit preference learning · asynchronous AI suggestions · designer agency
- **Relevance:** The implicit/asynchronous learning model mirrors KinemaFX's implicit preference-guided exploration mechanism.

#### 2.3 Crowd-Powered Parameter Analysis for Visual Design Exploration
- **Authors:** Yuki Koyama, Daisuke Sakamoto, Takeo Igarashi
- **Venue:** UIST 2014
- **Summary:** Uses crowdsourced preference feedback and a Gaussian-process surrogate model to help designers navigate large parametric visual-design spaces more efficiently.
- **Key ideas:** Crowd feedback · GP surrogate · parametric design navigation
- **Relevance:** Early influential work on preference-guided parametric design exploration — a direct predecessor of Design Adjectives.

#### 2.4 Photographic Lighting Design with Photographer-in-the-Loop Bayesian Optimization
- **Authors:** Kenta Yamamoto, Yuki Koyama, Yoichi Ochiai
- **Venue:** UIST 2022
- **Summary:** Applies human-in-the-loop Bayesian optimisation to the domain of photographic lighting design, where a large parameter space (light positions, intensities, colours) is navigated via iterative user feedback.
- **Relevance:** Another application of the human-in-the-loop BO paradigm that Design Adjectives also employs, in a different creative domain.

---

### 3. LLM-Assisted Creative & Design Tools

#### 3.1 Luminate: Structured Generation and Exploration of Design Space with Large Language Models for Human-AI Co-Creation
- **Authors:** Sangho Suh, Meng Chen, Bryan Min, Toby Jia-Jun Li, Haijun Xia
- **Venue:** CHI 2024 — DOI: [10.1145/3613904.3642400](https://doi.org/10.1145/3613904.3642400)
- **Summary:** Introduces a *structured multi-output* paradigm where an LLM identifies relevant *dimensions* and *values* for a creative task, then systematically generates diverse responses across those dimensions. This helps users perform divergent thinking and avoid early design fixation.
- **Key ideas:** LLM-based structured ideation · dimensional exploration · human–AI co-creation · avoiding premature convergence
- **Relevance:** Like KinemaFX, Luminate uses LLMs to help non-experts explore a structured design space iteratively. Both share the goal of guiding users beyond first-guess solutions.

#### 3.2 Inkspire: Sketch-Driven Generative AI for Design Ideation
- **Venue:** CHI 2025
- **Summary:** A system that creates a feedback loop between a designer's sketches and a generative model, helping avoid the design fixation common in purely text-to-image workflows. Sketch inputs constrain the generative space.
- **Key ideas:** Sketch-driven generation · design fixation prevention · multimodal input
- **Relevance:** Parallels KinemaFX's use of graphical (sketch) input alongside text to constrain and refine particle-effect search.

#### 3.3 Pail: LLM-Supported Exploration of the Program Design Space
- **Venue:** CHI 2025 — UC Berkeley
- **Summary:** Encourages developers to abstract their problem formulation and explore alternative code solutions using LLM assistance, mirroring the "breadth-first" design philosophy.
- **Key ideas:** LLM-guided exploration · alternative solution discovery · divergent design thinking
- **Relevance:** Both Pail and KinemaFX use LLMs to support multi-solution exploration rather than single-shot answers.

---

### 4. Sketch-Based & Motion-Driven Interaction

#### 4.1 Sketch2Anim: Storyboard-to-3D Animation via Multi-Conditional Motion Generation
- **Venue:** SIGGRAPH 2025
- **Summary:** Translates 2D storyboard sketches (keyposes + trajectory strokes) into coherent 3D animations using a conditional motion-diffusion model. A neural mapper bridges the 2D-to-3D domain gap.
- **Key ideas:** Sketch-to-motion · storyboard control · diffusion models for animation · trajectory input
- **Relevance:** KinemaFX also accepts trajectory sketches as intent expressions; Sketch2Anim shows how the same sketch modality is used for character animation.

#### 4.2 SketchiMo: Expressive Sketch-Based Character Motion Editing
- **Venue:** SIGGRAPH
- **Summary:** Allows expressive editing of articulated character motion through a "sketch space" — users draw strokes to adjust motion properties (trajectories, timing, spatial relationships) via sketch-based optimisation.
- **Key ideas:** Sketch-based motion editing · expressive control · spatiotemporal optimisation
- **Relevance:** Demonstrates the versatility of sketch + trajectory input for kinematic control — the same interaction paradigm KinemaFX adopts for particle effects.

#### 4.3 MotionDoodles
- **Summary:** An early sketch-based interface for creating character motions by drawing gesture sketches using a learned gesture vocabulary. Pioneered the idea that motion authoring can be driven by freehand strokes.
- **Relevance:** Foundational sketch-to-motion work that informs KinemaFX's graphical trajectory input.

---

### 5. Generative & Latent-Space Design Exploration

#### 5.1 Browsing the Latent Space (GET3D-based tool)
- **Summary:** Allows designers to visualise and interpolate between 3D shape models in a generative model's latent space, offering intuitive control over high-level design attributes.
- **Key ideas:** Latent space browsing · 3D shape generation · visual interpolation
- **Relevance:** Both this work and Design Adjectives explore how to give designers structured access to a generative model's latent space; Design Adjectives uses Gaussian processes while generative-model tools use learned latent dimensions.

#### 5.2 Interactive Generative AI Research Survey (2023–2025) — arxiv
- **Summary:** A survey of CHI/UIST papers in 2023–2025 on how generative AI tools can foster exploration rather than convergence — including techniques like latent-space visualisation, sketch-driven steering, and iterative refinement.
- **Key themes:** Latent sliders · β-VAE interpretable dimensions · designer agency in GenAI loops
- **Relevance:** Provides the broader academic context in which both target papers sit.

---

### 6. Particle Systems & Procedural VFX

#### 6.1 Particle Systems — A Technique for Modeling a Class of Fuzzy Objects
- **Author:** William T. Reeves
- **Venue:** ACM Transactions on Graphics, Vol. 2(2), 1983
- **Summary:** The foundational paper that defined particle systems as a procedural modelling technique for "fuzzy" phenomena (fire, smoke, clouds, waterfalls). Particles are governed by stochastic emission, force, and lifetime rules.
- **Relevance:** The theoretical foundation of the particle effects that KinemaFX is designed to help authors explore and customise.

#### 6.2 Particle Systems Used in Games (Unity / Unreal Documentation & Practice)
- **Summary:** Game engines expose particle systems through large multi-parameter editors (Unity Shuriken, Unreal Niagara). These complex inspector panels are exactly the "technical barrier" that KinemaFX aims to lower. Industry tools such as Unity's Visual Effect Graph have made some authoring more node-based, but remain inaccessible to non-experts.
- **Relevance:** Practical context motivating KinemaFX — shows why an intent-driven search tool is needed.

---

### 7. Human-in-the-Loop & Mixed-Initiative Systems

#### 7.1 Investigating Positive and Negative Qualities of Human-in-the-Loop Optimization for Designing Interaction Techniques
- **Venue:** HCI (arXiv, ~2022)
- **Summary:** An empirical study investigating how BO-led systems affect user agency and creativity. Finds a tension between AI efficiency and the user's sense of creative ownership.
- **Key ideas:** Designer agency · over-reliance risks · mixed-initiative balance
- **Relevance:** Highlights the design challenge that both KinemaFX and Design Adjectives must manage — keeping the human in creative control while the AI assists.

#### 7.2 Human-in-the-Loop Bayesian Optimization for ALL: Practical Applications in HCI Challenges
- **Venue:** GI Digital Library, 2025
- **Summary:** A tutorial resource covering single- and multi-objective HITL-BO foundations and their practical application in HCI contexts.
- **Relevance:** Foundational methodology directly applicable to the preference-learning backbone of Design Adjectives and related systems.

---

## Thematic Cross-Reference Table

| Paper | Particle / VFX | Param. Space Exploration | LLM / AI Assistance | Sketch / Motion Input | Preference Learning | Non-expert Focus |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **KinemaFX** (UIST '25) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Design Adjectives** (UIST '20) | ✅ (one domain) | ✅ | — | — | ✅ | ✅ |
| Design Galleries (SIGGRAPH '97) | ✅ | ✅ | — | — | — | ✅ |
| Sequential Gallery (SIGGRAPH '20) | — | ✅ | — | — | ✅ | ✅ |
| BO as Assistant (UIST '22) | — | ✅ | — | — | ✅ (implicit) | — |
| Crowd-Powered Params (UIST '14) | — | ✅ | — | — | ✅ | ✅ |
| Luminate (CHI '24) | — | ✅ | ✅ | — | — | ✅ |
| Inkspire (CHI '25) | — | ✅ | ✅ | ✅ | — | ✅ |
| Sketch2Anim (SIGGRAPH '25) | — | — | — | ✅ | — | ✅ |
| SketchiMo (SIGGRAPH) | — | — | — | ✅ | — | — |
| Particle Systems (Reeves '83) | ✅ | — | — | — | — | — |

---

## Key Research Themes Summary

### Theme A — Accessible Authoring for Complex Procedural Systems
Both target papers belong to a line of HCI research aiming to democratise complex technical authoring (CG, animation, materials) for non-expert users. The central tension is between expressive power and ease of use. Related work (Design Galleries, Sequential Gallery, KinemaFX) consistently shows that *structured, sample-based browsing* is more effective than manual parameter adjustment.

### Theme B — Intent-to-Parameter Bridging
A persistent research challenge is translating vague, high-level creative intent into precise low-level parameters. Solutions range from Gaussian-process models (Design Adjectives, Sequential Gallery), to LLMs (KinemaFX, Luminate), to sketch-based inputs (KinemaFX, Sketch2Anim, Inkspire). The trend is toward **multi-modal** intent expression.

### Theme C — Interactive & Iterative Exploration
Rather than one-shot generation, the most effective tools (KinemaFX, Design Adjectives, Sequential Gallery, Luminate) support *iterative* loops where the system refines its model of the user's intent over multiple interactions. This human-in-the-loop pattern balances AI automation with user control.

### Theme D — Kinematic / Motion as a First-Class Design Dimension
KinemaFX uniquely foregrounds *kinematic behavior* as a primary search and customisation axis. Related work in sketch-based animation (Sketch2Anim, SketchiMo, MotionDoodles) similarly treats motion trajectories as first-class design inputs, suggesting a broader trend toward motion-aware creative tools.

---

## Suggested Further Reading

| Topic | Where to Search |
|---|---|
| Bayesian optimisation in design | ACM DL — UIST/CHI, keyword: "human-in-the-loop optimization" |
| Particle system authoring | ACM DL — SIGGRAPH/UIST, keyword: "particle effect authoring" |
| LLM for design tools | ACM DL — CHI 2023–2025, keyword: "LLM creativity support" |
| Latent space exploration | arXiv cs.GR + cs.HC, keyword: "latent space design exploration" |
| Sketch-based animation | ACM DL — SIGGRAPH, keyword: "sketch-based motion control" |

---

*Research compiled: April 2026*
