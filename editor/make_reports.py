"""Build report visuals for the 1130 video: highlighted band stills + tilted hook cards."""
import os
from PIL import Image, ImageDraw, ImageFilter
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "broll/reports")
GREEN, RED = (34, 170, 70), (222, 34, 44)


def band(src, crop, rows, col, out, scale=3):
    im = Image.open(os.path.join(D, src)).convert("RGB").crop(crop)
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 120, 2))
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x0, y0, x1, y1 in rows:
        b = [(x0 - crop[0]) * scale, (y0 - crop[1]) * scale, (x1 - crop[0]) * scale, (y1 - crop[1]) * scale]
        d.rounded_rectangle(b, radius=14, fill=col + (55,), outline=col + (255,), width=7)
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    W, H = 1188, 704  # band oversize; letterbox on paper-white
    r = min(W / im.width, H / im.height)
    im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    bg = Image.new("RGB", (W, H), (250, 250, 248)); bg.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    bg.save(os.path.join(D, out))


def card(src, col, angle, out, width=330):
    im = Image.open(os.path.join(D, src)).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    pad = 10
    c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (255, 255, 255, 255))
    c.paste(im, (pad, pad))
    ImageDraw.Draw(c).rectangle([0, 0, c.width - 1, c.height - 1], outline=col + (255,), width=7)
    c = c.rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", (c.width + 60, c.height + 60), (0, 0, 0, 0))
    a = c.split()[3].point(lambda v: v * 110 // 255)
    blk = Image.new("RGBA", c.size, (0, 0, 0, 255)); blk.putalpha(a)
    sh.paste(blk, (34, 38), blk); sh = sh.filter(ImageFilter.GaussianBlur(12))
    sh.alpha_composite(c, (30, 30))
    sh.save(os.path.join(D, out))


band("normal.png", (25, 255, 460, 512), [(28, 263, 455, 288), (28, 314, 455, 328), (28, 465, 455, 479)], GREEN,
     "band_normal.png")
band("low_src.png", (20, 335, 400, 560), [(24, 378, 396, 398), (24, 399, 396, 419)], RED, "band_low.png")
card("normal.png", GREEN, 4, "card_normal.png")
card("low_src.png", RED, -4, "card_low.png")
print("ok")
