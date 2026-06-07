# Thesis Figure Production Prompts

This file contains clear figure specifications for Chapters 1 and 2. Use these prompts for AI-generated diagrams, and use the screenshot instructions where the figure must show real Unity/editor content.

General style for all diagrams:

- Academic thesis figure, clean 2D vector style.
- White background, no decorative background, no shadows, no 3D render unless explicitly requested.
- Use a restrained palette: dark navy text, light gray boxes, one accent color.
- Use readable sans-serif text.
- Avoid small text, pseudo-UI gibberish, watermarks, logos, and random labels.
- Prefer landscape 16:9 or 4:3 layout, export at high resolution.

---

## Chapter 1 Figures

### Figure 1.1 - Examples of Visual Effects in Modern Games and Films

**Type:** Real screenshot collage, not AI generated.

**Purpose:** Show that VFX are diverse and appear across gameplay, environment, cinematics, and UI feedback.

**Recommended layout:**

- A 2x2 grid with four equal panels.
- Add small panel labels only: `(a)`, `(b)`, `(c)`, `(d)`.
- Keep captions outside the image in the thesis, not inside the figure.

**Capture instructions:**

1. Capture or render four real examples:
   - `(a)` Fire/explosion/projectile effect.
   - `(b)` Magic spell, aura, healing, or ability effect.
   - `(c)` Environmental effect such as rain, snow, fog, dust, or smoke.
   - `(d)` UI or gameplay feedback effect such as hit flash, damage popup, or screen-edge warning.
2. Use similar crop size and camera distance for each panel.
3. Avoid copyrighted recognizable game UI if possible; Unity sample scenes or your own project assets are safer.
4. Assemble the four panels in PowerPoint, Word, Figma, or Photoshop.

**Do not use AI for this figure**, because the thesis should show real effects or real engine captures.

---

### Figure 1.2 - Unity Inspector Panel for a Particle System

**Type:** Unity editor screenshot, not AI generated.

**Purpose:** Demonstrate that a single Shuriken particle system exposes many configurable modules.

**Capture instructions:**

1. Open Unity and select a GameObject with a `ParticleSystem` component.
2. In the Inspector, expand or reveal the module list.
3. Make sure these module names are visible if available:
   - `Emission`
   - `Shape`
   - `Velocity over Lifetime`
   - `Color over Lifetime`
   - `Size over Lifetime`
   - `Renderer`
4. Crop tightly around the Inspector panel.
5. Hide unrelated project windows and avoid personal file paths if visible.

**Do not use AI for this figure**, because AI-generated editor UI usually creates unreadable or fake controls.

---

### Figure 1.3 - The Naming and Visual Ambiguity Problem in VFX

**Type:** AI-generated diagram.

**Purpose:** Explain why filename search is unreliable: file names can be cryptic, and the same word can refer to visually or behaviorally different effects.

**Prompt:**

Create a clean academic 2D vector infographic on a solid white background. The title at the top is: "Naming and Visual Ambiguity in VFX Libraries".

Use a two-column layout.

Left column title: "Cryptic Asset Names"
- Draw a folder icon and a simple list of filenames in a monospaced font:
  - FX_01b
  - ps_sparkle_v3
  - CFXR_Hit_A
  - vfx_MagicOrb02
- Add a small red warning icon beside the list.
- Add a short label under the list: "Name does not describe appearance or motion".

Right column title: "Same Name, Different Effects"
- Draw two square preview boxes side by side.
- Both boxes are labeled "fireball".
- In the first box, draw a fast horizontal fire projectile with a narrow orange trail.
- In the second box, draw a slow expanding fire burst with a circular shockwave.
- Add a short label under the boxes: "Same keyword, different behavior".

Use dark navy text, light gray outlines, orange/red only for fire and warning marks. Keep the layout balanced, readable, and minimal. No realistic 3D rendering, no game screenshots, no complex background, no extra text.

**Negative prompt / constraints:**

No fake software interface, no detailed file browser, no unreadable text, no logos, no watermark, no dark background.

---

### Figure 1.4 - Semantic vs. Kinematic Similarity Matrix

**Type:** AI-generated diagram.

**Purpose:** Show that semantic similarity and kinematic similarity are different dimensions.

**Prompt:**

Create a clean academic 2D vector diagram on a solid white background titled: "Semantic Similarity vs. Kinematic Similarity".

Draw a 2x2 matrix with clear row and column labels.

Column labels:
- Left column: "Fire semantics"
- Right column: "Ice semantics"

Row labels:
- Top row: "Spiral motion"
- Bottom row: "Linear / radial motion"

Cells:
- Top-left: label "Fire spiral"; draw orange fire particles following a spiral path.
- Top-right: label "Ice spiral"; draw blue ice particles following the same spiral path.
- Bottom-left: label "Fire projectile"; draw orange fire particles moving left to right in a straight line.
- Bottom-right: label "Fire ring"; draw an orange circular fire shockwave expanding outward.

Add two callout arrows:
- Between the two top cells: "Same kinematics, different semantics".
- Between the two bottom fire cells: "Same semantics, different kinematics".

Use consistent simple particle icons and path arrows. Keep all text large and readable. No photorealism, no 3D render, no background decoration.

---

## Chapter 2 Figures

### Figure 2.1 - Unity Particle System Module Relationships

**Type:** AI-generated technical diagram.

**Purpose:** Show how a particle system is controlled by multiple interacting modules.

**Prompt:**

Create a clean technical block diagram in 2D vector style on a solid white background. The title is: "Unity Particle System Module Relationships".

Place one central rectangle labeled: "Particle System Core".

Around it, place six module rectangles:
- Emission
- Shape
- Velocity and Noise
- Color over Lifetime
- Size over Lifetime
- Renderer

Use arrows from the central core to each module. Add subtle secondary arrows between related modules:
- Shape -> Velocity and Noise
- Color over Lifetime -> Renderer
- Size over Lifetime -> Renderer

At the bottom, add a small note: "Final visual effect emerges from combined module parameters".

Use navy text, light gray boxes, and one blue accent color for arrows. Keep labels readable and evenly spaced. No fake Unity UI, no icons that look like real software logos, no 3D objects.

---

### Figure 2.2 - Unity VFX Prefab Component Hierarchy

**Type:** Prefer Unity hierarchy screenshot; AI diagram acceptable if no suitable prefab is available.

**Purpose:** Show that one VFX prefab can contain many child objects and component types.

**Option A: Screenshot instructions**

1. Open Unity and select a complex VFX prefab.
2. Expand the prefab in the Hierarchy window.
3. Capture a crop showing the parent and child objects.
4. Good visible object names include:
   - `VFX_FireBurst`
   - `Core_Burst`
   - `Sparks`
   - `Smoke`
   - `Glow_Light`
   - `Trail`
5. If possible, show the Inspector beside it with component names such as `ParticleSystem`, `MeshRenderer`, `Light`, or `TrailRenderer`.

**Option B: AI diagram prompt**

Create a clean 2D tree diagram on a solid white background titled: "Example VFX Prefab Component Hierarchy".

Draw a root node labeled: "VFX_FireBurst Prefab".

Below it, draw child nodes:
- Core_Burst - ParticleSystem
- Sparks - ParticleSystem
- Smoke - ParticleSystem
- Glow_Light - Light
- Trail - TrailRenderer
- Mesh_Flash - MeshRenderer
- Material_Fire - Material Reference

Use connecting tree lines to show parent-child hierarchy. Use small component icons as simple geometric symbols, not real Unity icons. Keep the text readable and aligned. No fake editor interface, no random extra nodes.

---

### Figure 2.3 - Retrieval Evaluation Metrics: Hit@k and MRR@k

**Type:** AI-generated diagram.

**Purpose:** Explain how ranking position affects Hit@k and reciprocal rank.

**Prompt:**

Create a clean academic 2D infographic on a solid white background titled: "Retrieval Metrics for Ranked Results".

Use three vertical columns labeled:
- Scenario A: Correct item at rank 1
- Scenario B: Correct item at rank 3
- Scenario C: Correct item at rank 5

Each column contains five stacked result boxes labeled Rank 1, Rank 2, Rank 3, Rank 4, Rank 5.

Highlight the correct item in green:
- Scenario A: highlight Rank 1.
- Scenario B: highlight Rank 3.
- Scenario C: highlight Rank 5.

Under each column, display:
- Scenario A: "Hit@1 = 1, Hit@3 = 1, MRR@5 = 1.00"
- Scenario B: "Hit@1 = 0, Hit@3 = 1, MRR@5 = 0.33"
- Scenario C: "Hit@1 = 0, Hit@3 = 0, MRR@5 = 0.20"

Add a small legend: "Green = first relevant result".

Use light gray result boxes, dark navy text, green highlight, and precise alignment. No 3D, no icons, no decorative background, no extra metrics.

---

### Figure 2.4 - Transformer Self-Attention Mechanism

**Type:** AI-generated technical diagram.

**Purpose:** Visualize scaled dot-product attention used by Transformer models.

**Prompt:**

Create a clean 2D technical block diagram on a solid white background titled: "Scaled Dot-Product Attention".

The flow should go from bottom to top.

Bottom inputs:
- Query Q
- Key K
- Value V

Pipeline:
1. Query Q and Key K enter a block labeled "Matrix Multiply: Q x K^T".
2. The output enters a block labeled "Scale by 1 / sqrt(d_k)".
3. The output enters a block labeled "Softmax".
4. The Softmax output and Value V enter a final block labeled "Matrix Multiply with V".
5. The top output is labeled "Attention(Q, K, V)".

Show the Value V path bypassing the first three blocks and joining only at the final matrix multiplication block.

Add the formula in a side box:
Attention(Q,K,V) = softmax(QK^T / sqrt(d_k))V

Use light blue blocks, gray arrows, dark navy labels, and large readable text. No decorative neural network background, no tiny equations, no 3D.

---

### Figure 2.5 - Cosine Similarity and Distance Geometric View

**Type:** AI-generated diagram.

**Purpose:** Show that cosine similarity depends on the angle between two embedding vectors.

**Prompt:**

Create a clean 2D geometric vector diagram on a solid white background titled: "Cosine Similarity Between Embedding Vectors".

Draw a simple x-y coordinate plane with an origin.

Draw two arrows starting at the origin:
- Vector A, labeled "Query vector".
- Vector B, labeled "Asset vector".

Vector A and Vector B should point in similar upper-right directions with a small angle between them.

Draw a curved arc between the vectors and label it "theta".

Place the formula beside the plot:
cosine similarity = cos(theta)

Add a small explanatory note:
"Smaller angle = higher similarity"

Use dark navy labels, blue and orange vectors, thin gray axes, and readable text. No perspective view, no 3D, no background grid unless very subtle.

---

### Figure 2.6 - Image Embedding vs. VLM Description Path Comparison

**Type:** AI-generated pipeline diagram.

**Purpose:** Compare direct image embeddings with the thesis pipeline that converts rendered VFX into textual descriptions before embedding.

**Prompt:**

Create a clean 2D pipeline comparison diagram on a solid white background titled: "Two Paths for Visual Effect Representation".

Use two horizontal pipelines stacked vertically.

Top pipeline title: "Direct Image Embedding Path"
Boxes connected left to right:
1. "Rendered VFX Frames"
2. "Image Encoder"
3. "Visual Feature Vector"

Bottom pipeline title: "VLM Description Path Used in This Thesis"
Boxes connected left to right:
1. "Rendered VFX Frames"
2. "Vision-Language Model"
3. "Text Description"
4. "Text Embedding Model"
5. "Semantic Feature Vector"

Under the bottom pipeline, add a bracket labeled:
"Captures appearance, temporal behavior, and natural-language meaning"

Use a slightly stronger accent color for the bottom pipeline to indicate the chosen approach. Keep all boxes aligned and equal height. Use readable sans-serif text. No fake brand logos, no unreadable text, no background decoration.

---

### Figure 2.7 - HSV Color Space Cylinder

**Type:** AI-generated diagram.

**Purpose:** Explain HSV features used for color representation in VFX analysis.

**Prompt:**

Create a clean academic diagram of the HSV color space as a cylinder on a solid white background. The title is: "HSV Color Space".

Draw a simple cylinder in perspective.

Represent:
- Hue H as a circular arrow around the top rim, colored through red, yellow, green, cyan, blue, and magenta.
- Saturation S as a radial arrow from the central vertical axis to the outer edge, labeled "Saturation S: center to edge".
- Value V as a vertical arrow from bottom to top, labeled "Value V: dark to bright".

Show the bottom of the cylinder as dark/black and the top as bright colors. Keep the shape simple and diagrammatic, not photorealistic.

Use large readable labels and thin clean arrows. No heavy shadows, no complex lighting, no textured background, no extra color spaces.

---

## Export Checklist

Before inserting figures into Word:

- Check that every text label is readable at thesis print size.
- Crop away unnecessary margins.
- Use consistent figure width across the chapter.
- Use captions in Word/Markdown, not embedded as long text inside the image.
- Keep source images in a separate folder so figures can be regenerated later.
