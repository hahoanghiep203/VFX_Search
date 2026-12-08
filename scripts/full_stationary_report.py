"""Audit and report the UE inventory, native captures, caption database and exact-target results."""
import collections
import json
import statistics
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]/"output/full-stationary-dec02"
RUN=ROOT/"pipeline"
def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,obj):
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(obj,encoding="utf-8"); tmp.replace(p)

def audit():
    inventory=read(ROOT/"inventory/manifest.json")["records"]
    expected={r["asset_path"] for r in inventory if r["placeable"]}
    out={}
    for p in sorted(ROOT.glob("captures/*/manifest.json")):
        m=read(p); r,=m["records"]; frames=r["frames"]
        assert len(frames)==40 and m["camera_mode"]=="stationary" and m["floor_opacity"]==.5
        assert m["capture_background"]=="charcoal_sky_charcoal_checkerboard_floor"
        assert not r.get("capture_error") and r["view_count"]==1 and r["resolution"]==384
        cam,=frames[0]["camera_framing"]; counts=[]; zero=0
        for i,f in enumerate(frames):
            assert f["t"]==(i+1)/8 and f["camera_framing"]==[cam]
            img,=f["images"]
            with Image.open(img) as im:
                assert im.size==(384,384) and im.format=="PNG"
                im.verify()
            count=f.get("count")
            if count is None and "niagara_reported_emitter_counts" in f: count=sum(f["niagara_reported_emitter_counts"])
            if count is not None: counts.append(count); zero+=int(count==0)
        assert r["asset_path"] not in out
        out[r["asset_path"]]={"manifest":str(p.relative_to(ROOT).as_posix()),"name":r["name"],"pack":r["source_pack"],"type":r["asset_type"],
          "emitters":r["emitter_count"],"dependencies":len(r["dependencies"]),"parameters":r["user_parameters"],"camera":cam,
          "reported_count_samples":len(counts),"peak_reported_particles":max(counts,default=None),"zero_count_samples":zero}
    assert set(out)==expected, (len(out),len(expected))
    write(ROOT/"extraction-audit.json",json.dumps(out,indent=2))
    return out

def report():
    inv=read(ROOT/"inventory/manifest.json"); rs=inv["records"]
    state=read(ROOT/"capture-state.json")
    caps=list((RUN/"captions").glob("*.json"))
    audit_data=read(ROOT/"extraction-audit.json") if (ROOT/"extraction-audit.json").exists() else {}
    types=collections.Counter(r["asset_type"] for r in rs)
    lines=["# Unreal VFX: extraction, vision, database and exact-target evaluation",
      "", "Run: December 2, 2026 · Project: UE CLI · Engine build: "+str(inv["engine_version"]), "",
      f"## Coverage\n\nLive registry: **{len(rs)} assets** ({dict(types)}). Completed fresh captures: **{len(state['completed'])}/{state['expected']}**; cached vision records: **{len(caps)}**. Standalone emitters are inventoried, not treated as complete effects. This is a separate run directory; earlier library data is preserved.",
      "", "## 1. Native extraction and field dictionary", "",
      "| Layer | Fields and interpretation |","|---|---|",
      "| Run | Schema and engine versions, capture time in UTC, background, floor opacity, camera mode, record count. |",
      "| Registry | Asset name, object path, package path, asset class, source pack (first content folder), placeable flag, direct package dependencies. Object path identifies the effect across runs. |",
      "| Niagara | Emitter handles, enabled state, standard/stateless mode, compilation flag, simulation target where available, enabled renderer classes, exposed user parameter names/types. These are asset settings, not measured pixels or runtime parameter values. |",
      "| Capture | One stationary front view; 384 × 384 PNG, opaque output alpha, charcoal sky, continuous charcoal checker floor at 50% material opacity. 40 samples at 8 Hz (0.125–5.000 s); no sample at zero. Per-asset distance, aim and zoom can differ; within each clip they must not. Previous capture bounds helped choose the shot, but all input PNGs in this run are new. |",
      "| Per time sample | Seconds, PNG path, world-space actor bounds center and half-extents in cm, camera position/rotation and optical zoom/shift. Niagara reports per-emitter particle counts when available; Cascade reports a component total. Missing or zero telemetry does not prove the effect is invisible. |",
      "| Not extracted | Per-particle positions, true velocities/accelerations, per-particle RGB, precise emission lifetime, simulation seed, authored gameplay triggers or intended meaning. Five seconds is the observation window, not an asset lifetime. |",
      "", "Complete registry, including skipped emitters: [inventory](inventory/manifest.json). Each raw capture manifest retains **all 40 samples** and the PNG paths. The [capture ledger](capture-state.json) tracks progress.",
      "", "## 2. Blind visual captioning", "",
      "Local Ollama Gemma 4 12B IT Q8_0 receives image bytes and layout instructions, not asset names, pack names, filenames or emitter metadata. Six evenly spaced samples (0.125, 1.125, 2.125, 3.000, 4.000, 5.000 s) are resized to 192 px tiles in a single chronological row. Only six of the 40 frames enter vision; the motion conversion uses all 40. The prompt asks for one or two sentences describing visible color, shape and motion, ignoring floor/background; invisible effects may be described as indistinguishable. Temperature 0, seed 42, context 4096, generation cap 192 tokens. A caption is an inference, not ground truth: intermittent bursts can be missed and apparent movement can be hallucinated.",
      "", "## 3. Conversion and database", "",
      "The backend builds a JSON search database, not a SQL table. Each stable ID combines asset name and a hash of its object path. S stores the caption/raw text and, after indexing, a Qwen3 4B text embedding. K stores the five-second duration, origin, axis, one SystemBounds component, trail, count curve, inferred role/shape/weight and tags. Unreal (X,Y,Z) cm maps to (Y,Z,X)/100 meters; AABB corners are center ± half-extents. Position uses the system bounds center, not a particle trajectory. The adapter sums Niagara counts; missing counts default to zero in K. Color trail is empty by design. K tags can use asset **name** as well as caption and bounds: only the VLM stage is name-blind. Source metadata links the raw manifest, emitter/renderer details, dependencies and the six model-input images.",
      "", "## 4. Benchmark protocol and interpretation", "",
      "The full benchmark uses the archived backend’s PromptK profile, exact asset IDs as relevance labels, top five retrieval, semantic-only, K-only and three fusion weights (70/30, 50/50, 30/70). Strict Hit@1/3 asks whether the exact target appears by rank 1/3; MRR@5 scores 1/rank or zero. Generated cases combine three prompt levels with three K-menu levels per indexed effect. They are generated **from the indexed records** and test self-retrieval, not independent human relevance. Visually interchangeable duplicates still count as misses. The five prewritten pilot queries are separate and were evaluated against only five candidates.",
      "", "Pilot with five independently specified visual descriptions: semantic-only Hit@1 4/5, Hit@3 5/5, MRR@5 0.90; K-only Hit@1 3/5, Hit@3 4/5, MRR@5 0.75. [Pilot results](../stationary-pipeline-dec02/benchmark/05_benchmark_report.md)."]
    if audit_data:
        no_counts=sum(a["reported_count_samples"]==0 for a in audit_data.values())
        lines+=["",f"**Validated extraction:** {len(audit_data)} unique systems, {40*len(audit_data):,} readable PNGs at expected timestamps and one unchanged camera per clip. {no_counts} systems had no particle-count samples. PNG verification is not a visual quality judgment. [Machine-readable asset audit](extraction-audit.json)."]
    if (RUN/"search.json").exists() and (RUN/"benchmark/05_benchmark_report.md").exists():
        scores=(RUN/"benchmark/05_benchmark_report.md").read_text(encoding="utf-8-sig").splitlines()
        lines+=["","### Full-library measured results",""]+[s for s in scores if s.startswith("|")][:7]+["","[Full benchmark report](pipeline/benchmark/05_benchmark_report.md) · [every query and ranked IDs](pipeline/benchmark/04_benchmark_rows.jsonl) · [searchable JSON database](pipeline/benchmark/03_qwen_database.qwen3-embedding_4b.json) · [model digests and input hashes](pipeline/pipeline.json)."]
    else: lines+=["","**Full-library scores:** not yet available in this snapshot."]
    lines+=["","## 5. Per-asset evidence","","| Asset | Pack | Type | Niagara handles | Direct deps | Capture | VLM description |","|---|---|---|---:|---:|---|---|"]
    captions={v["prefabPath"]:v["S"]["description"] for v in map(read,caps)}
    for r in rs:
        a=audit_data.get(r["asset_path"]); status=f"[40 frames]({a['manifest']})" if a else ("metadata only" if not r["placeable"] else "see ledger")
        lines.append("| "+" | ".join(str(x).replace("|","\\|").replace("\n"," ") for x in [r["name"],r["source_pack"],r["asset_type"],r["emitter_count"],len(r["dependencies"]),status,captions.get(r["asset_path"],"—")])+" |")
    write(ROOT/"REPORT.md","\n".join(lines)+"\n")

if __name__=="__main__": report()
