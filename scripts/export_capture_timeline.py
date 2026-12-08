"""Export a five-second, 8 fps front-view clip and timestamped storyboard."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

run = Path(sys.argv[1])
record, = [r for r in json.loads((run / "manifest.json").read_text(encoding="utf-8-sig"))["records"] if r["placeable"]]
frames = record["frames"]
assert len(frames) == 40 and all(abs(f["t"] - (i+1)/8) < 1e-5 for i,f in enumerate(frames))
sheet = Image.new("RGB", (8*144, 32+5*166), "#18212e")
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("segoeui.ttf", 14)
draw.text((8,5), f"{record['name']}   |   Front view   |   8 fps   |   5 seconds", font=font, fill="white")
clip = []
for i, frame in enumerate(frames):
    with Image.open(frame["images"][0]) as im:
        img = im.convert("RGB")
    x, y = (i % 8)*144, 32+(i//8)*166
    sheet.paste(img.resize((144,144),Image.Resampling.LANCZOS), (x,y))
    draw.text((x+4,y+145), f"{frame['t']:.3f} s", font=font, fill="white")
    # Preserve the individual sample even when adjacent rendered images are identical.
    tile = Image.new("RGB", (img.width, img.height+22), "#18212e")
    tile.paste(img,(0,0))
    ImageDraw.Draw(tile).text((6,img.height), f"{frame['t']:.3f} s", font=font, fill="white")
    clip.append(tile)
sheet.save(run/"timeline.jpg",quality=94)
# APNG stores 125 ms exactly (GIF timing is limited to centiseconds).
clip[0].save(run/"loop.png",save_all=True,append_images=clip[1:],duration=125,loop=0)
with Image.open(run/"loop.png") as out:
    assert out.n_frames == 40
    for i in range(40):
        out.seek(i)
        assert out.info["duration"] == 125
print("Verified 40 animation frames, 125 ms each.")
