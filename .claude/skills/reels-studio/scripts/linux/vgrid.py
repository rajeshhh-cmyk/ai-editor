"""vgrid <out.jpg> <cols> <tileW> files...
A contact sheet of 9:16 snapshots, each labelled with its file name, with the platform safe zones in red: top 200 px,
bottom 380 px, right rail x > 950 from y 900. Linux version of vgrid.swift."""
import os, sys
from PIL import Image, ImageDraw, ImageFont

if len(sys.argv) < 5: sys.exit(__doc__)
out, cols, tw, files = sys.argv[1], int(sys.argv[2]), int(float(sys.argv[3])), sys.argv[4:]
th, k = round(tw * 16 / 9), tw / 1080
rows = -(-len(files) // cols)
sheet = Image.new("RGB", (tw * cols, th * rows))
d, font, red = ImageDraw.Draw(sheet), ImageFont.load_default(15), (255, 40, 40)


def dashed(x0, y0, x1, y1):
    for x in range(int(x0), int(x1), 8):
        for y in (y0, y1): d.line((x, y, min(x + 4, x1), y), fill=red)
    for y in range(int(y0), int(y1), 8):
        for x in (x0, x1): d.line((x, y, x, min(y + 4, y1)), fill=red)


for i, f in enumerate(files):
    x, y = i % cols * tw, i // cols * th
    with Image.open(f) as im: sheet.paste(im.convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
    for a, b, c, e in ((0, 0, 1080, 200), (0, 1540, 1080, 1920), (950, 900, 1080, 1540)):
        dashed(x + a * k + 1, y + b * k + 1, x + c * k - 2, y + e * k - 2)
    name = os.path.splitext(os.path.basename(f))[0]
    d.rectangle(d.textbbox((x + 6, y + 5), name, font=font), fill="black")
    d.text((x + 6, y + 5), name, font=font, fill="yellow")
sheet.save(out, quality=80)
