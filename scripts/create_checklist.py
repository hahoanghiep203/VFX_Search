import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = openpyxl.Workbook()

# ── Styles ─────────────────────────────────────────
header_font = Font(name="Calibri", bold=True, size=11, color="FFFFFF")
header_fill = PatternFill("solid", fgColor="2F5496")
section_font = Font(name="Calibri", bold=True, size=11)
section_fill_a = PatternFill("solid", fgColor="D6E4F0")
section_fill_b = PatternFill("solid", fgColor="E2EFDA")
normal_font = Font(name="Calibri", size=10)
check_font = Font(name="Calibri", size=10)
test_font = Font(name="Calibri", size=10, bold=True, color="C00000")
thin_border = Border(
    left=Side(style="thin", color="B0B0B0"),
    right=Side(style="thin", color="B0B0B0"),
    top=Side(style="thin", color="B0B0B0"),
    bottom=Side(style="thin", color="B0B0B0"),
)
wrap = Alignment(wrap_text=True, vertical="top")

def style_header(ws, row):
    for col in range(1, 7):
        cell = ws.cell(row=row, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

def style_section(ws, row, fill):
    for col in range(1, 7):
        cell = ws.cell(row=row, column=col)
        cell.font = section_font
        cell.fill = fill
        cell.border = thin_border

def style_row(ws, row, is_test=False):
    for col in range(1, 7):
        cell = ws.cell(row=row, column=col)
        cell.font = test_font if is_test else normal_font
        cell.alignment = wrap
        cell.border = thin_border

# ═════════════════════════════════════════════════════
# Sheet 1: Person A — Stage 1
# ═════════════════════════════════════════════════════
ws_a = wb.active
ws_a.title = "Person A - Stage 1"

# Column widths
ws_a.column_dimensions["A"].width = 6
ws_a.column_dimensions["B"].width = 36
ws_a.column_dimensions["C"].width = 42
ws_a.column_dimensions["D"].width = 10
ws_a.column_dimensions["E"].width = 14
ws_a.column_dimensions["F"].width = 18

# Header
headers = ["#", "Task", "Detail", "Status", "Priority", "Notes"]
for col, h in enumerate(headers, 1):
    ws_a.cell(row=1, column=col, value=h)
style_header(ws_a, 1)

tasks_a = [
    ("section", "A0: Setup", ""),
    ("A0.1", "Install Unity 2021.3+ LTS", "Editor environment"),
    ("A0.2", "Install Newtonsoft JSON", "com.unity.nuget.newtonsoft-json"),
    ("A0.3", "Get OpenAI API key", "For GPT-4o-mini + embedding"),
    ("A0.4", "Create folder structure", "Assets/Editor/VFXPipeline/, VFXData/"),
    ("A0.5", "Collect VFX prefab assets", "Place in Assets/Effects/"),

    ("section", "A1: Black Box Sampling", ""),
    ("A1.1", "Write VFXBlackBoxSampler.cs", "Core sampler script"),
    ("A1.2", "Pre-simulation setup", "randomSeed=42, playOnAwake=false"),
    ("A1.3", "Duration calculation", "Looping vs one-shot, cap 15s"),
    ("A1.4", "Sampling at 8 midpoints", "Avoid t=0 and t=end"),
    ("A1.5", "GetParticles() all sub-systems", "Collect positions, colors, sizes"),
    ("A1.6", "Local → world space conversion", "Check simulationSpace per system"),
    ("A1.7", "Sub-emitter detection", "Auto-switch to progressive simulation"),
    ("A1.8", "✅ TEST: sample 1 prefab", "FX_Fireball → verify non-zero counts"),

    ("section", "A1b: Frame Capture (optional)", ""),
    ("A1b.1", "Write FrameCapturer.cs", "Camera setup, render to PNG"),
    ("A1b.2", "Auto-frame camera", "Position based on effect bounds"),
    ("A1b.3", "✅ TEST: capture 1 prefab", "Verify PNG with visible effect"),

    ("section", "A2: Kinematic Extraction (K)", ""),
    ("A2.1", "Write KinematicExtractor.cs", "Main K extraction script"),
    ("A2.2", "PCA → symmetry axis", "Power iteration on 3×3 covariance"),
    ("A2.3", "Emission origin", "Centroid of first snapshot"),
    ("A2.4", "Shape classification", "circle / cylinder / sphere by ratio"),
    ("A2.5", "Spherical coordinate conversion", "Aligned to symmetry axis"),
    ("A2.6", "Trail computation", "Boundary 20%, mean Δ(r,θ,φ), 8 steps"),
    ("A2.7", "Trail normalization", "Divide Δr by initial radius r₀"),
    ("A2.8", "Color trail extraction", "Mean HSV+A per time step"),
    ("A2.9", "✅ TEST: K on FX_Fireball", "axis ≈ up, trail shows upward motion"),

    ("section", "A3: Semantic Extraction (S)", ""),
    ("A3.1", "Write SemanticClient.cs", "API client for OpenAI"),
    ("A3.2", "API key via EditorPrefs", "Not hardcoded"),
    ("A3.3", "Text standardization", "GPT-4o-mini prompt"),
    ("A3.4", "Text embedding", "text-embedding-3-small → 1536-dim"),
    ("A3.5", "✅ TEST: S on FX_Fireball", "Verify description + embedding length"),

    ("section", "A4: Database Build", ""),
    ("A4.1", "Write RepresentationBuilder.cs", "Batch pipeline orchestrator"),
    ("A4.2", "Per-effect JSON output", "Individual R files"),
    ("A4.3", "Combined database.json", "All R in one file"),
    ("A4.4", "Progress tracking", "Resume via progress.txt"),
    ("A4.5", "✅ TEST: full batch run", "All prefabs processed, fix errors"),

    ("section", "A5: Editor UI", ""),
    ("A5.1", "Write VFXPipelineWindow.cs", "Build button + progress bar"),

    ("section", "🔀 HANDOFF", ""),
    ("—", "Deliver database.json to Person B", "The contract interface"),
]

row = 2
for task in tasks_a:
    if task[0] == "section":
        ws_a.cell(row=row, column=1, value="")
        ws_a.cell(row=row, column=2, value=task[1])
        ws_a.cell(row=row, column=3, value=task[2])
        ws_a.cell(row=row, column=4, value="")
        ws_a.cell(row=row, column=5, value="")
        ws_a.cell(row=row, column=6, value="")
        style_section(ws_a, row, section_fill_a)
    else:
        is_test = "TEST" in task[1] or "✅" in task[1]
        priority = "🟡 Optional" if "optional" in task[1].lower() or "1b" in task[0] else "🔴 Core"
        if "HANDOFF" in task[0] or "—" in task[0]:
            priority = ""
        ws_a.cell(row=row, column=1, value=task[0])
        ws_a.cell(row=row, column=2, value=task[1])
        ws_a.cell(row=row, column=3, value=task[2])
        ws_a.cell(row=row, column=4, value="☐")
        ws_a.cell(row=row, column=5, value=priority)
        ws_a.cell(row=row, column=6, value="")
        style_row(ws_a, row, is_test)
    row += 1

# Freeze top row
ws_a.freeze_panes = "A2"

# ═════════════════════════════════════════════════════
# Sheet 2: Person B — Stage 2
# ═════════════════════════════════════════════════════
ws_b = wb.create_sheet("Person B - Stage 2")

ws_b.column_dimensions["A"].width = 6
ws_b.column_dimensions["B"].width = 36
ws_b.column_dimensions["C"].width = 42
ws_b.column_dimensions["D"].width = 10
ws_b.column_dimensions["E"].width = 14
ws_b.column_dimensions["F"].width = 18

for col, h in enumerate(headers, 1):
    ws_b.cell(row=1, column=col, value=h)
style_header(ws_b, 1)

tasks_b = [
    ("section", "B0: Setup", ""),
    ("B0.1", "Create mock database.json", "3-5 fake effects for testing"),
    ("B0.2", "Setup Unity project", "Same project or separate test project"),
    ("B0.3", "Install Newtonsoft JSON", "Same as Person A"),
    ("B0.4", "Get OpenAI API key", "For query embedding"),

    ("section", "B1: Query Construction", ""),
    ("B1.1", "Text-only query mode", "Embed text → S_query, K=null"),
    ("B1.2", "Example-based query mode", "Sample prefab → S + K"),
    ("B1.3", "Mixed query mode", "Text + reference + slider"),
    ("B1.4", "Weight normalization", "Ensure wS + wK = 1.0"),

    ("section", "B2: Distance Functions", ""),
    ("B2.1", "Write VFXSearch.cs", "All distance + search logic"),
    ("B2.2", "Semantic distance", "Cosine on 1536-dim vectors"),
    ("B2.3", "Trail distance", "Per-step Euclidean in Δ(r,θ,φ)"),
    ("B2.4", "Duration distance", "Exponential decay factor"),
    ("B2.5", "Color trail distance", "Circular hue + saturation + value"),
    ("B2.6", "Combined kinematic distance", "0.50×trail + 0.15×dur + 0.35×color"),
    ("B2.7", "Total distance", "wS × Ds + wK × Dk"),
    ("B2.8", "✅ TEST: mock data ranking", "Known distances → correct order"),

    ("section", "B3: Normalization", ""),
    ("B3.1", "Z-score computation", "μ, σ for Ds and Dk (offline)"),
    ("B3.2", "Store norm stats in database", "Add to database.json"),
    ("B3.3", "Normalized search function", "(d - μ) / σ before weighting"),

    ("section", "B4: Search & Ranking", ""),
    ("B4.1", "Brute-force search", "Loop all, sort by distance"),
    ("B4.2", "Top-K retrieval", "Return best K=8 results"),
    ("B4.3", "✅ TEST: known queries", "\"fire\" → fire effects first"),

    ("section", "B5: Search UI", ""),
    ("B5.1", "Write VFXSearchWindow.cs", "EditorWindow for search"),
    ("B5.2", "Text input field", "Natural language query box"),
    ("B5.3", "wS / wK slider", "Semantic ↔ Kinematic balance"),
    ("B5.4", "Reference prefab slot", "Drag & drop for example-based"),
    ("B5.5", "Results list display", "Name, distance, thumbnail"),
    ("B5.6", "Click to preview", "Instantiate in Scene view"),
    ("B5.7", "Click to select", "Highlight in Project window"),
    ("B5.8", "Iterative refinement", "Click result → new reference"),

    ("section", "B6: Adaptation", ""),
    ("B6.1", "Build LLM adaptation prompt", "Effect K context + user intent"),
    ("B6.2", "Parse LLM output", "parameter: old → new format"),
    ("B6.3", "Display suggestions in UI", "Show what to change"),
    ("B6.4", "(Optional) Auto-apply changes", "Modify prefab params via script"),

    ("section", "B7: Validation & Testing", ""),
    ("B7.1", "Within-artwork consistency test", "Same artwork → smaller Dk"),
    ("B7.2", "Retrieval accuracy test", "Manual ground-truth cases"),
    ("B7.3", "Weight sensitivity analysis", "wS at 0, 0.25, 0.5, 0.75, 1.0"),
    ("B7.4", "User study design", "8-12 participants, 3 conditions"),
    ("B7.5", "Conduct user study", "Time, satisfaction, SUS scores"),

    ("section", "🔀 RECEIVE REAL DATA", ""),
    ("B8.1", "Swap mock → real database.json", "Replace with Person A's output"),
    ("B8.2", "Recompute Z-score normalization", "With real distribution"),
    ("B8.3", "✅ TEST: end-to-end", "Real query → real results"),
]

row = 2
for task in tasks_b:
    if task[0] == "section":
        ws_b.cell(row=row, column=1, value="")
        ws_b.cell(row=row, column=2, value=task[1])
        ws_b.cell(row=row, column=3, value=task[2])
        ws_b.cell(row=row, column=4, value="")
        ws_b.cell(row=row, column=5, value="")
        ws_b.cell(row=row, column=6, value="")
        style_section(ws_b, row, section_fill_b)
    else:
        is_test = "TEST" in task[1] or "✅" in task[1]
        if "Optional" in task[1]:
            priority = "🟢 Extension"
        elif any(x in task[0] for x in ["B6", "B3", "B7"]):
            priority = "🟡 After core"
        else:
            priority = "🔴 Core"
        if "—" in task[0]:
            priority = ""
        ws_b.cell(row=row, column=1, value=task[0])
        ws_b.cell(row=row, column=2, value=task[1])
        ws_b.cell(row=row, column=3, value=task[2])
        ws_b.cell(row=row, column=4, value="☐")
        ws_b.cell(row=row, column=5, value=priority)
        ws_b.cell(row=row, column=6, value="")
        style_row(ws_b, row, is_test)
    row += 1

ws_b.freeze_panes = "A2"

# ═════════════════════════════════════════════════════
# Sheet 3: Timeline
# ═════════════════════════════════════════════════════
ws_t = wb.create_sheet("Timeline")

ws_t.column_dimensions["A"].width = 10
ws_t.column_dimensions["B"].width = 12
ws_t.column_dimensions["C"].width = 35
ws_t.column_dimensions["D"].width = 35
ws_t.column_dimensions["E"].width = 25

t_headers = ["Week", "Sync Point", "Person A (Stage 1)", "Person B (Stage 2)", "Deliverable"]
for col, h in enumerate(t_headers, 1):
    ws_t.cell(row=1, column=col, value=h)
style_header(ws_t, 1)

timeline = [
    ("Week 1", "Agree format", "Setup + Black box sampling\n(A0, A1)", "Setup + Mock data\n(B0)", "Mock database.json"),
    ("Week 2", "", "K extraction: PCA, trail\n(A2)", "Query + Distance functions\n(B1, B2)", ""),
    ("Week 3", "", "S extraction: API, embed\n(A3)", "Normalization + Search\n(B3, B4)", ""),
    ("Week 4", "📦 HANDOFF", "Full batch → database.json\n(A4, A5)", "Search UI\n(B5)", "Real database.json"),
    ("Week 5", "Swap data", "Polish + fix errors\n(A4.5 redo)", "Swap mock→real + Adaptation\n(B6, B8)", ""),
    ("Week 6", "Joint test", "Support + fixes", "Validation + User study\n(B7)", "Final system"),
]

for i, t in enumerate(timeline):
    row = i + 2
    for col, val in enumerate(t, 1):
        cell = ws_t.cell(row=row, column=col, value=val)
        cell.font = normal_font
        cell.alignment = wrap
        cell.border = thin_border
    if "HANDOFF" in t[1]:
        for col in range(1, 6):
            ws_t.cell(row=row, column=col).font = Font(name="Calibri", bold=True, size=10, color="C00000")

ws_t.freeze_panes = "A2"
ws_t.row_dimensions[2].height = 40
ws_t.row_dimensions[3].height = 40
ws_t.row_dimensions[4].height = 40
ws_t.row_dimensions[5].height = 40
ws_t.row_dimensions[6].height = 40
ws_t.row_dimensions[7].height = 40

# Save
output = r"d:\F1\VFXsearch\Note\implementation_checklist.xlsx"
wb.save(output)
print(f"Saved: {output}")
