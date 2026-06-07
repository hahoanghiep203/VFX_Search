# Front Matter — HUST Thesis Template

> [!IMPORTANT]
> **HUST required document order:**
> 1. Front cover
> 2. Project assignment page (supervisor signature required)
> 3. Acknowledgments + Abstract (**1 page**, student signatures required)
> 4. Table of Contents
> 5. List of Figures
> 6. List of Tables
> 7. Main chapters (Ch 1–8)
> 8. Appendices
> 9. References
> 10. Back cover

---

## 1. Front Cover

> **HANOI UNIVERSITY OF SCIENCE AND TECHNOLOGY**
>
>
>
> **FINAL PROJECT**
>
> **AI-Powered Retrieval Pipeline of Complex Visual Effects**
>
>
> **HA HOANG HIEP**
> Hiep.HH224270@sis.hust.edu.vn
>
> **DOAN NGUYEN NAM**
> Nam.DN224298@sis.hust.edu.vn
>
> Major: Digital Communication and Multimedia Engineering
>
>
> Supervisor: Dr. Nguyen Dinh Van
>
> School: School of Electrical and Electronic Engineering
>
>
>
> **HANOI, 6/2026**

---

## 2. Project Assignment Page

> [!NOTE]
> This page must have your supervisor's signature. Get Dr. Nguyen Dinh Van to fill in, sign, and write his full name on this page.

**Project Title:**
AI-Powered Retrieval Pipeline of Complex Visual Effects

**Description:**
Design and implement a retrieval system for visual effects (VFX) assets in Unity that allows users to search using natural language descriptions. The system treats each VFX asset as an opaque, simulatable object and constructs a dual representation combining semantic meaning from vision-language model descriptions and kinematic behavior from runtime simulation observations. The retrieval engine ranks effects using a weighted fusion of semantic and kinematic distances, enabling intent-driven VFX discovery without requiring knowledge of engine-specific parameters.

**Requirements:**
1. Develop a black-box VFX data extraction pipeline in Unity that captures multi-view rendered frames and per-component kinematic telemetry from VFX prefabs.
2. Build a semantic representation using vision-language model descriptions and text embeddings.
3. Build a kinematic representation using structured multi-component motion, color, and shape descriptors.
4. Implement a search engine with weighted semantic-kinematic fusion.
5. Evaluate the system using automated retrieval benchmarks on a dataset of 44 VFX effects.

---

## 3. Acknowledgments + Abstract (MUST FIT ON 1 PAGE)

> [!WARNING]
> Per HUST rules, Acknowledgments and Abstract must be on **one single page** together, and both students must **sign and write their full names** at the bottom of this page.

### Acknowledgments

We would like to express our sincere gratitude to our supervisor, Dr. Nguyen Dinh Van, for his invaluable guidance and continuous support throughout this project. We also thank the School of Electrical and Electronic Engineering at Hanoi University of Science and Technology for providing the academic environment and resources that made this work possible. Finally, we thank our families for their unwavering support throughout our studies.

### Abstract

Visual effects (VFX) assets in game engines combine particle emitters, meshes, shaders, and lighting into complex, opaque packages that are difficult to search using conventional keyword methods. This project proposes a simulation-based retrieval pipeline that treats each VFX asset as a black box. Instead of parsing internal asset files, the system runs each effect inside the Unity engine, captures its visible behavior over time, and constructs two complementary representations: a semantic representation (S) from vision-language model descriptions and text embeddings, and a kinematic representation (K) from sampled motion trails, color histories, and component structure. At query time, users provide natural language descriptions and the system ranks results using a weighted combination of semantic and kinematic distances.

The system was implemented as three components: a Unity Editor extension for VFX data extraction (C#), a Python search backend for embedding and ranking, and a web-based survey interface for evaluation. Experiments on 44 Unity VFX effects show that semantic-only retrieval achieves Strict Hit@1 of 0.9545 on the Full44 benchmark, while light kinematic fusion at weights (0.7, 0.3) remains competitive at 0.9091. An oracle diagnostic confirms perfect retrieval when query-side kinematic intent is aligned, validating the representation design. Through this project, we developed skills in Unity engine scripting, Python backend development, LLM integration, and information retrieval system design.

<br><br>

| | |
|---|---|
| Ha Hoang Hiep | Doan Nguyen Nam |
| *(signature)* | *(signature)* |

---

## 4. Table of Contents

> [!TIP]
> Auto-generate in Word using heading styles. Structure:

```
Chapter 1: Introduction
   1.1 Background and Motivation
   1.2 Problem Statement
   1.3 Research Objectives
   1.4 Scope and Constraints
   1.5 Thesis Structure

Chapter 2: Theoretical Background
   2.1 Visual Effects in Real-Time Engines
   2.2 Information Retrieval Fundamentals
   2.3 Large Language Models and Text Embeddings
   2.4 Vision-Language Models
   2.5 Kinematic Analysis for VFX

Chapter 3: Related Work
   3.1 Design Space Exploration
   3.2 Vision-Language Models for Content Description
   3.3 VFX Authoring and Retrieval
   3.4 Research Gap Summary

Chapter 4: System Design and Methodology
   4.1 System Architecture Overview
   4.2 Black-Box Simulation and Data Acquisition
   4.3 Semantic Representation S
   4.4 Kinematic Representation K
   4.5 Query Processing
   4.6 Score Normalization and Fusion
   4.7 LLM-Based Adaptation Roadmap

Chapter 5: Implementation
   5.1 Development Environment
   5.2 Unity CLI — VFX Extraction Module
   5.3 Search Backend — Python Engine
   5.4 Survey Website
   5.5 Benchmark Infrastructure

Chapter 6: Experiments and Results
   6.1 Experimental Setup
   6.2 Full44 Benchmark Results
   6.3 Query10 Benchmark Results
   6.4 Comparison with v001 Full22
   6.5 Qualitative Results
   6.6 Runtime Performance

Chapter 7: Discussion, Limitations, and Future Work
   7.1 Discussion
   7.2 Limitations
   7.3 Future Work

Chapter 8: Conclusion

Appendices
   Appendix A: Full List of 44 VFX Effects
   Appendix B: Complete Benchmark Tables
   Appendix C: Example VLM Descriptions
   Appendix D: Example Normalized K Records

References
```

---

## 5. List of Figures

> [!TIP]
> Auto-generate in Word. Expected ~25–30 figures across all chapters.

---

## 6. List of Tables

> [!TIP]
> Auto-generate in Word. Expected ~12–15 tables across all chapters.

---

## List of Abbreviations

| Abbreviation | Full Form |
|---|---|
| VFX | Visual Effects |
| LLM | Large Language Model |
| VLM | Vision-Language Model |
| S | Semantic Representation |
| K | Kinematic Representation |
| HSVA | Hue, Saturation, Value, Alpha |
| MRR | Mean Reciprocal Rank |
| PCA | Principal Component Analysis |
| GPU | Graphics Processing Unit |
| API | Application Programming Interface |
| JSON | JavaScript Object Notation |
| CLIP | Contrastive Language-Image Pre-training |
| NLP | Natural Language Processing |
| IR | Information Retrieval |
| URP | Universal Render Pipeline |
| HDRP | High Definition Render Pipeline |
| UI | User Interface |
| GIF | Graphics Interchange Format |
| PNG | Portable Network Graphics |
