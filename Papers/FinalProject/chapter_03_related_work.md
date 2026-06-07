# Chapter 3: Related Work

This chapter reviews prior work related to the proposed retrieval pipeline. The system developed in this thesis sits at the intersection of three research areas: design space exploration for high-dimensional visual content, vision-language models for connecting rendered media with natural-language descriptions, and VFX authoring or retrieval systems that address motion, simulation, and asset reuse. Each area contributes useful ideas, but none of them alone solves the practical problem addressed in this thesis: retrieving suitable executable VFX assets from a library using both semantic appearance and kinematic behavior.

The review is organized around the same conceptual separation used by the proposed system. Section 3.1 discusses design space exploration, where the main concern is helping users navigate large creative spaces without manually controlling every parameter. Section 3.2 reviews vision-language approaches, which provide the semantic channel used to describe rendered VFX frames. Section 3.3 discusses VFX authoring and retrieval, including particle systems and the most closely related VFX-specific work. Section 3.4 summarizes the research gap and explains how the proposed black-box, dual-representation retrieval pipeline addresses it.


## 3.1 Design Space Exploration

Design space exploration studies how users can navigate a large set of possible designs when the relationship between parameters and visual output is difficult to understand directly. This problem is highly relevant to VFX authoring. A modern effect is rarely controlled by one intuitive parameter. Instead, the final visual result emerges from the interaction of emission rates, lifetimes, color curves, velocities, noise fields, mesh renderers, shaders, sub-emitters, lights, and animation timing. A non-expert user may know the desired perceptual result, such as *"a slow blue healing circle that expands gently from the ground"*, but the actual implementation may require coordinated edits across many low-level modules.

### 3.1.1 Design Galleries

Design Galleries introduced one of the earliest influential approaches for helping users explore high-dimensional visual parameter spaces [18]. The system generated diverse samples from a parameterized design space and arranged them into a gallery. Users could then browse visual alternatives instead of specifying exact numerical values. The important insight is that creative users often reason by comparison. It is easier to choose the closest example from a set of visible candidates than to write down the exact parameter vector that would generate the desired result.

This thesis adopts the same broad motivation, but the technical problem is different. Design Galleries assumes that the system can generate or sample the design space. In contrast, the VFX retrieval problem starts from an existing library of authored assets. The goal is not to uniformly sample new effects, but to rank existing effects according to how well they match a user's intent. A retrieval system must therefore compare the query to stored assets, and the comparison must account for both visual meaning and temporal behavior.

### 3.1.2 Sequential Gallery

Sequential Gallery extends visual exploration by decomposing high-dimensional optimization into a sequence of smaller two-dimensional selection tasks [20]. The system uses Bayesian optimization to propose candidates based on earlier user selections. This reduces the cognitive burden of searching a large design space because the user does not need to understand every parameter at once. The approach is especially useful when the design can be refined interactively over several rounds.

However, the interaction model assumed by Sequential Gallery is still an iterative optimization process. The user examines generated candidates, selects preferred ones, and waits for the system to adapt the next set of suggestions. This differs from the retrieval workflow targeted in this thesis. In many production or student project settings, the user already has an asset library and wants a ranked list immediately. The system must support a first-pass search operation before any later adaptation or refinement step.

### 3.1.3 Design Adjectives

Design Adjectives is particularly relevant because it connects subjective language with visual parameter spaces [16]. It models adjectives such as "rugged", "playful", or "elegant" through Gaussian processes learned from user feedback. This work shows that subjective creative intent can be formalized and connected to parametric designs. It is close to the motivation of this thesis because VFX search queries are also subjective and perceptual. A user does not usually search for an exact numeric emission rate; the user searches for an effect that feels like a burst, shield, aura, slash, projectile, or portal.

The limitation of this family of approaches is the cost of learning a mapping for a particular design space. A Gaussian-process model requires observations, labels, or user feedback that are specific to the target parameters. This creates a burden when the asset library changes or when the system is applied to a new package. The method proposed in this thesis avoids per-library aesthetic model training by using pre-trained vision-language and text embedding models. Instead of learning a new model for every VFX package, it renders the effects, describes them, embeds the descriptions, and compares them in a shared semantic space.

### 3.1.4 Luminate and LLM-Assisted Exploration

Luminate represents a more recent direction in which large language models are used to structure creative exploration [15]. Rather than treating the design process as purely numerical optimization, Luminate uses language models to identify dimensions of variation and generate alternatives across those dimensions. This is relevant because it shows that language models can help users articulate and explore design intent. The proposed VFX retrieval system follows a related idea, but applies it to executable visual effects. The model is not only asked to generate text suggestions; it is used as part of a retrieval pipeline that observes rendered media and produces searchable semantic descriptions.

Taken together, design space exploration research establishes three ideas that are important for this thesis. First, creative design spaces are often too large and too indirect for manual parameter search. Second, visual comparison is a practical way for users to express preference. Third, subjective language can be connected to computational representations. The proposed system builds on these ideas, but shifts the problem from interactive generation to retrieval over existing VFX assets.

> **[Figure 3.1]** - *Conceptual difference between design space exploration and VFX asset retrieval. Design space exploration samples or optimizes within a parameter space, while the proposed system ranks already-authored executable VFX assets using semantic and kinematic distances.*
>
> *(Insert side-by-side diagram: left, parameter space sampled into gallery candidates; right, VFX library ranked by query similarity.)*


## 3.2 Vision-Language Models for Content Description

Vision-language models provide the foundation for the semantic representation used in this thesis. A VFX asset is difficult to search using only its filename or metadata because these fields are often incomplete, inconsistent, or unrelated to the actual rendered behavior. A model that can inspect rendered frames and produce a natural-language description makes it possible to derive searchable semantic information from the effect itself.

### 3.2.1 CLIP and Image-Text Alignment

CLIP is one of the most influential models in this area [7]. It learns aligned image and text embeddings through contrastive training on large-scale image-text pairs. After training, an image and a matching text prompt should be close in the shared embedding space, while unrelated image-text pairs should be farther apart. This enables zero-shot classification and image-text retrieval without task-specific labeled data. For many static-image retrieval problems, this is a strong and practical representation.

The direct CLIP-style approach is less straightforward for VFX. A visual effect is a temporal process, not a single static image. A single frame may show only the beginning of an explosion, the middle of a projectile trail, or the final fade-out of a portal. It may miss the movement pattern that makes the effect recognizable. For example, a radial fire burst and a linear fire projectile can both contain orange particles, glow, and smoke in a single frame, but their behavior over time is different. Likewise, a healing circle and a shield aura may share color and transparency but differ in expansion, rotation, and duration.

### 3.2.2 Video-Language Retrieval

Video-language retrieval extends image-language alignment to moving content, and related work such as CLIP2Video explores how visual sequences can be connected to textual queries [8]. These approaches are relevant because VFX are also sequences. However, the proposed pipeline uses a staged method rather than relying only on direct visual embeddings. It first renders a sequence of frames from the VFX asset, arranges them into contact sheets, and asks a vision-language model to produce a textual description. That description is then embedded by a text embedding model.

This staged method has several advantages for the thesis problem. First, the generated text can explicitly mention temporal behavior such as expanding, spiraling, pulsing, rising, falling, or fading. Second, the description can integrate information across multiple camera views and time steps. Third, the final representation is aligned with how users naturally search. A user is more likely to write *"fast purple slash with sparks"* than to provide an image feature vector. By converting rendered evidence into language, the system bridges the gap between visual media and user queries.

### 3.2.3 Gemma 4 for VFX Description

Gemma 4 is used in this thesis as the main vision-language model for description generation [10]. Its multimodal capabilities make it suitable for processing rendered VFX contact sheets. The model observes visual evidence instead of relying on asset names. This distinction is important because VFX libraries often contain identifiers such as `FX_01b`, `CFXR_Hit_A`, or `MagicOrb_02`, which provide little reliable semantic information. A generated description can include color, material impression, motion, shape, intensity, and likely gameplay role.

The output of the vision-language model is not used directly as the final ranking score. Instead, it becomes the source text for the semantic embedding channel. The text embedding model maps both database descriptions and user queries into the same dense vector space. Semantic distance can then be computed using cosine distance, as described in Chapter 2. This design separates description generation from retrieval scoring, making the pipeline easier to inspect and debug. If a result is wrong, the description can be read by a human to determine whether the error came from visual interpretation or from the embedding/ranking stage.

### 3.2.4 Relevance to the Proposed Semantic Channel

This approach differs from direct image embedding in a way that is especially important for VFX retrieval. Direct visual embeddings may capture color and shape, but they do not necessarily expose the language-level concepts that users care about. A VLM description can state that an effect is "a blue circular shield expanding outward with a glowing rim", which captures visual element, shape, motion, and use case in one representation. This makes the semantic channel more interpretable and better aligned with natural-language search.


## 3.3 VFX Authoring and Retrieval

### 3.3.1 Particle Systems and Modern VFX Authoring

The technical foundation of VFX authoring can be traced to particle systems. Reeves introduced particle systems as a method for representing fuzzy natural phenomena such as fire, smoke, clouds, and explosions [4]. Instead of modeling a complex volumetric object as a fixed mesh, the system represents it as many small particles whose collective behavior creates the final appearance. Each particle may have its own position, velocity, color, size, transparency, and lifetime.

Modern real-time engines have greatly expanded this idea. Unity Shuriken provides a module-based particle system with controls for emission, shape, velocity, color, size, noise, collision, sub-emitters, and rendering. Unity VFX Graph and Unreal Niagara extend particle authoring through node-based or stack-based systems, often running simulations on the GPU. These tools are powerful, but they also make retrieval difficult. Two effects may look similar while being implemented through very different internal structures, and two effects with similar component structures may look very different after rendering.

### 3.3.2 Limitations of Metadata-Based Asset Search

Traditional asset search mechanisms are not designed for this complexity. Marketplaces and project folders usually depend on names, tags, thumbnails, and manually written descriptions. These fields are useful but incomplete. Names can be cryptic, tags can be too broad, and thumbnails cannot capture temporal behavior. A single image of an effect cannot reveal whether it moves outward, rotates, loops, fades slowly, or bursts instantly. As a result, users often need to open effects in the engine and preview them manually.

The retrieval problem is therefore not only a language problem but also a representation problem. A system must decide what information about each VFX asset should be stored and compared. If the representation is based only on text, it may miss motion. If it is based only on rendered pixels, it may miss semantic intent. If it depends on parsing prefab internals, it may fail on locked, compiled, version-specific, or engine-specific assets. The proposed system addresses this by treating each effect as an opaque but executable object.

### 3.3.3 KinemaFX

KinemaFX is the closest prior work to this thesis [13]. It recognizes that kinematic behavior is central to VFX intent and combines natural-language queries with graphical trajectory sketches for VFX exploration and customization. This is highly relevant because it moves beyond pure keyword search and acknowledges that users may think about motion when searching for effects. A user may want an effect that travels in an arc, expands in a circle, or follows a curved path, regardless of whether it is fire, ice, smoke, or magic.

### 3.3.4 Differences from This Thesis

The proposed system differs from KinemaFX in three important ways. First, it does not require the user to provide a trajectory sketch. Sketch input can be expressive, but it is also an additional interaction burden. The search system in this thesis is designed to support ordinary natural-language queries and optional structured kinematic preferences. This makes the first search step lighter and more accessible to users who may not know how to draw the desired trajectory precisely.

Second, the proposed system uses black-box simulation rather than relying on internal prefab parsing. The pipeline instantiates each VFX asset in Unity, simulates it, captures rendered frames, and samples observable runtime data. This means the system is concerned with what the effect actually does when executed, not with how the author happened to organize its internal components. This distinction is important for real asset libraries, where packages may mix Shuriken systems, mesh renderers, trail renderers, lights, shaders, and nested prefabs.

Third, the retrieval score exposes semantic and kinematic similarity as separate channels combined through weighted fusion. This gives the user or evaluator explicit control over the ranking behavior. A semantic-heavy search can prioritize appearance and theme, while a kinematic-heavy search can prioritize motion and timing. This is different from approaches that compress all evidence into a single opaque score. The explicit separation supports both analysis and interaction: benchmark results can report how each channel behaves, and users can decide which aspect matters more for a particular search.

The position of this thesis in relation to prior VFX work is therefore practical rather than purely generative. The system does not attempt to synthesize a new effect from scratch, and it does not claim to solve full automatic VFX authoring. Instead, it supports the common production workflow of finding an existing close match and then adapting it if necessary. This is a realistic intermediate goal because authored VFX libraries already exist, but their contents are hard to search.


## 3.4 Research Gap Summary

### 3.4.1 Missing Requirements in Existing Work

The reviewed literature provides important foundations, but leaves a gap for practical VFX asset retrieval. Design space exploration shows how users can browse or optimize complex creative spaces, but most systems assume either generated candidates or a parameterized design space that can be sampled. Vision-language models connect rendered visual content to language, but direct image or video retrieval does not by itself provide a structured representation of VFX motion. VFX-specific systems recognize the importance of motion, but may require trajectory sketches, authoring assumptions, or interaction modes that are not ideal for immediate asset-library search.

The core gap is the absence of a retrieval framework that satisfies all of the following requirements:

1. **Asset-library retrieval**: the system should search existing authored VFX assets rather than only generating new candidates.
2. **Black-box operation**: the system should not depend on parsing internal prefab files, shader code, or engine-specific component graphs.
3. **Semantic representation**: the system should understand what the effect appears to be, using visual evidence rather than only filenames.
4. **Kinematic representation**: the system should compare how the effect moves and evolves over time.
5. **Interpretable fusion**: the user should be able to control the balance between appearance similarity and motion similarity.

### 3.4.2 Position of the Proposed System

This thesis addresses the gap by treating VFX assets as opaque but simulatable objects. Each effect is executed in the engine and observed through rendered frames and sampled runtime behavior. The semantic channel is built from VLM-generated descriptions and text embeddings. The kinematic channel is built from structured measurements such as component trajectories, color histories, shape labels, and behavior tags. The final ranking is produced through weighted fusion of semantic and kinematic distances.

> **[Table 3.1]** - *Comparison of related approaches.*

| Work | Main idea | Relation to this thesis |
|---|---|---|
| Design Galleries [18] | Visual browsing of generated design alternatives | Inspires gallery-style exploration, but does not rank existing executable VFX assets |
| Sequential Gallery [20] | Bayesian optimization through sequential visual choices | Supports iterative design, while this thesis focuses on immediate retrieval from a library |
| Design Adjectives [16] | Maps subjective adjectives to design parameters | Similar intent-driven framing, but requires learned models for a target design space |
| Luminate [15] | Uses LLMs to structure creative design exploration | Related language-driven design support, but not specialized for executable VFX retrieval |
| CLIP [7] | Aligns images and text in a shared embedding space | Foundation for multimodal retrieval, but single-image alignment is limited for temporal VFX |
| Gemma 4 [10] | Multimodal model for image and text understanding | Used to describe rendered VFX frame sequences before text embedding |
| KinemaFX [13] | VFX exploration using natural language and trajectory sketches | Closest prior work; this thesis differs through black-box simulation, VLM descriptions, and explicit S/K fusion |

In summary, previous research motivates the components of the proposed system but does not combine them in the same way. The contribution of this thesis is the integration of black-box simulation, semantic description, kinematic analysis, and weighted retrieval into a single pipeline for VFX asset search. This positioning also motivates the methodology in Chapter 4, where the system architecture is described in detail.
