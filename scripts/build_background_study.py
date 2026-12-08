"""Assemble matched native UE renders; never recolor the images."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
names = ["NS_ActiveAtom", "NS_Absorption_Blue", "NS_Smoke_Plume", "NS_Chimney_Smoke", "NS_Explosion"]
paths = sorted(root.glob("*/manifest.json"))
backgrounds = {json.loads(p.read_text(encoding="utf-8-sig")).get("capture_background") for p in paths}
if len(backgrounds) != 1:
    raise ValueError("Use a single capture background per study directory.")
charcoal_default = backgrounds == {"charcoal_sky_charcoal_checkerboard_floor"}
labels = ["A   Charcoal" if charcoal_default else "A   Current sky", "B   Neutral gray",
          "C   Pale sky" if charcoal_default else "C   Charcoal", "D   Midnight blue"]
records = {r["name"]: r for p in paths for r in json.loads(p.read_text(encoding="utf-8-sig"))["records"]}
canvas = Image.new("RGB", (1024, 40 + len(names) * 255), "#18202c")
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype("segoeui.ttf", 19)
for col, label in enumerate(labels):
    draw.text((12 + col * 256, 6), label, font=font, fill="white")
for row, name in enumerate(names):
    frames = records[name]["frames"]
    i = max(range(len(frames)), key=lambda j: (min(0.7,frames[j]["camera_framing"][0]["probe_coverage"]), -abs(j-6)))
    f = frames[i]
    original = Path(f["images"][0])
    y = 40 + row * 255
    draw.text((12, y), f"{name}   /   {f['t']:.2f} s", font=font, fill="white")
    images = [original] + [original.with_name(f"{key}_frame_{i+1:04d}.png")
                           for key in ("gray","pale_sky" if charcoal_default else "charcoal","navy")]
    colors = []
    for col, p in enumerate(images):
        with Image.open(p) as im:
            pic = im.convert("RGB")
            colors.append(pic.getpixel((8,8)))
            canvas.paste(pic.resize((220,220),Image.Resampling.LANCZOS), (col*256+16, y+29))
    print(name, colors)
canvas.save(root / "comparison.png")
