"""Pixel, pack, renderer and telemetry audit independent of caption/benchmark jobs."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from full_stationary_report import ROOT,read,write

audit=read(ROOT/"extraction-audit.json")
inventory=read(ROOT/"inventory/manifest.json")["records"]
pack_total=Counter(r["source_pack"] for r in inventory)
pack_render=Counter()
targets, renderers=Counter(),Counter()
rows=[]
for path,a in audit.items():
    r,=read(ROOT/a["manifest"])["records"]
    pack_render[r["source_pack"]]+=1
    for em in r["niagara_emitters"]:
        targets[em.get("simulation_target","unreported")]+=1
        renderers.update(em["renderer_types"])
    digests=set(); changes=[]; previous=None; centers=[]; extents=[]; nonopaque=0; all_dark=0
    for f in r["frames"]:
        with Image.open(f["images"][0]) as im:
            if "A" in im.getbands() and im.getchannel("A").getextrema()!=(255,255): nonopaque+=1
            rgb=np.array(im.convert("RGB"))
        digests.add(hashlib.sha256(rgb.tobytes()).digest())
        all_dark+=int(not np.any(rgb))
        if previous is not None:
            changes.append(float((np.max(np.abs(rgb.astype(np.int16)-previous),axis=2)>=8).mean()))
        previous=rgb.astype(np.int16)
        centers.append(f["bounds_center"]); extents.append(f["bounds_extent"])
    rows.append(dict(asset=path,name=r["name"],pack=r["source_pack"],distinct_rgb_frames=len(digests),
                     max_changed_fraction=max(changes),mean_changed_fraction=sum(changes)/len(changes),
                     nonopaque_frames=nonopaque,black_frames=all_dark,
                     bounds_center_range_cm=np.ptp(centers,axis=0).tolist(),max_half_extent_cm=np.max(extents,axis=0).tolist(),
                     peak_reported_particles=a["peak_reported_particles"],manifest=a["manifest"]))
write(ROOT/"pixel-quality.json",json.dumps(rows,indent=2))
lines=["# Extraction quality and coverage appendix","",
       "All figures use decoded source PNGs from the December 2 stationary run, not contact sheets or model predictions.","",
       f"- {len(rows)} clips, {len(rows)*40:,} PNGs; {sum(x['black_frames'] for x in rows)} entirely black frames and {sum(x['nonopaque_frames'] for x in rows)} non-opaque frames.",
       f"- {sum(x['distinct_rgb_frames']==1 for x in rows)} clips are pixel-identical throughout. {sum(x['max_changed_fraction']<.001 for x in rows)} clips never change by 8 or more channel values across even 0.1% of the image between consecutive samples.",
       f"- {sum(x['peak_reported_particles']==0 for x in rows)} clips have a reported peak count of zero. GPU readback, static assets, missing external inputs and invisible particles are distinct possibilities; these flags are not removal criteria.",
       "- The change fraction compares each of 39 adjacent pairs using an 8/255 threshold in any RGB channel. It measures visible change against a fixed camera, not semantic correctness; still-visible decals can score zero. No background subtraction or per-particle tracking is claimed.","",
       "## Packs","", "| Source folder | Inventory | Rendered systems | Metadata only |","|---|---:|---:|---:|"]
for pack,n in pack_total.most_common(): lines.append(f"| {pack} | {n} | {pack_render[pack]} | {n-pack_render[pack]} |")
lines+=["","## Niagara renderer evidence","","Simulation target counts across embedded handles: "+str(dict(targets))+". Enabled renderer-class occurrences (not distinct assets): "+str(dict(renderers))+".",
        "","## Per-effect quality","","| Effect | Distinct RGB frames / 40 | Peak changed area | Peak reported particles | Raw extraction |","|---|---:|---:|---:|---|"]
for x in rows:
    lines.append(f"| {x['name']} | {x['distinct_rgb_frames']} | {x['max_changed_fraction']:.2%} | {x['peak_reported_particles']} | [manifest]({x['manifest']}) |")
lines+=["","[Machine-readable quality measurements](pixel-quality.json) · [Pipeline report](REPORT.md)"]
write(ROOT/"QUALITY.md","\n".join(lines)+"\n")
