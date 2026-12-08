"""Send only anonymous timestamped pixels and the prompt to local Ollama."""
import argparse
import base64
import json
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument("manifest", type=Path)
p.add_argument("output", type=Path)
args = p.parse_args()
frames = json.loads(args.manifest.read_text(encoding="utf-8-sig"))["records"][0]["frames"]
indices = sorted({round(i * (len(frames) - 1) / 7) for i in range(8)})
out = args.output
out.mkdir(parents=True, exist_ok=True)
canvas = Image.new("RGB", (4 * 256, ((len(indices)+3)//4) * 280), "#18202c")
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype("segoeui.ttf", 16)
for n, i in enumerate(indices):
    frame = frames[i]
    x, y = (n % 4) * 256, (n // 4) * 280
    with Image.open(frame["images"][0]) as im:
        canvas.paste(im.convert("RGB").resize((256,256), Image.Resampling.LANCZOS), (x,y))
    draw.text((x+8,y+256), f"{frame['t']:.2f} s", font=font, fill="white")
sheet = out / "timeline.png"
canvas.save(sheet)
prompt = "Describe the visible VFX and how it changes over the timestamped image sequence."
payload = {"model":"gemma4:12b-it-q8_0","prompt":prompt,"stream":False,"think":False,
           "images":[base64.b64encode(sheet.read_bytes()).decode("ascii")],
           "options":{"temperature":0,"num_ctx":4096,"num_predict":512,"seed":42}}
r = requests.post("http://127.0.0.1:11434/api/generate",json=payload,timeout=900)
r.raise_for_status()
result = r.json()
assert result.get("done") and result["response"].strip()
report = {k:result.get(k) for k in ("model","response","done_reason","eval_count")}
report["prompt"] = prompt
(out/"result.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=True))
