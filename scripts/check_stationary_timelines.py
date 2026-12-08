"""Validate five fixed shots and make a synchronized comparison from their PNGs."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
rows = []
report = {}
for manifest in sorted(root.glob("*/manifest.json")):
    m = json.loads(manifest.read_text(encoding="utf-8-sig"))
    assert m["camera_mode"] == "stationary"
    record, = m["records"]
    name = record["name"]
    frames = record["frames"]
    camera, = frames[0]["camera_framing"]
    assert {"position_cm","rotation_deg","projection_zoom","center_x","center_y"} <= camera.keys()
    assert len(frames) == 40
    for i, f in enumerate(frames):
        assert f["camera_framing"] == [camera] and len(f["images"]) == 1
        assert f["t"] == (i+1)/8
    rows.append((name, frames))
    report[name] = {"camera":camera,"frames":len(frames),"directory":manifest.parent.name}
assert len(report) == len(rows) == 5
font = ImageFont.truetype("segoeui.ttf", 16)
animation = []
for i in range(40):
    page = Image.new("RGB", (750, 560), "#17202c")
    draw = ImageDraw.Draw(page)
    for j, (name, frames) in enumerate(rows):
        x, y = (j%3)*250, (j//3)*280
        draw.text((x+8,y+3), name, font=font, fill="white")
        with Image.open(frames[i]["images"][0]) as im:
            page.paste(im.convert("RGB").resize((250,250),Image.Resampling.LANCZOS),(x,y+26))
    draw.text((524,365), f"Stationary camera\n8 fps  /  5 seconds\n{(i+1)/8:.3f} s", font=font, fill="white", spacing=8)
    animation.append(page)
animation[0].save(root/"comparison.png",save_all=True,append_images=animation[1:],duration=125,loop=0)
(root/"verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({name:v["directory"] for name,v in report.items()}))
