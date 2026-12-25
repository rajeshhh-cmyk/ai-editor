"""ocr <image|video> <out.json> [--at SECONDS] [--find "phrase"]...
Text recognition (Tesseract) for screenshots and screen recordings the creator supplies. Writes the same sidecar as
capture.mjs: {size, lines: [{text, rect, conf}], finds: {phrase: [[x, y, w, h] per line] per match}}, in pixels with a
top-left origin. REELS_LANG picks the language. Linux version of ocr.swift."""
import csv, io, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
from media import FFMPEG

a = sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
if not shutil.which("tesseract"): sys.exit("tesseract is not installed (Debian/Ubuntu: apt-get install tesseract-ocr)")
src, out, at, finds = a[0], a[1], 0.0, []
for k, v in zip(a[2::2], a[3::2]):
    if k == "--at": at = float(v)
    elif k == "--find": finds.append(v)

code = os.environ.get("REELS_LANG", "en-US").replace("_", "-").split("-")[0].lower()
have = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split()
want = {"en": "eng", "mr": "mar", "hi": "hin", "es": "spa", "de": "deu", "fr": "fra", "pt": "por", "it": "ita",
        "gu": "guj", "ta": "tam", "te": "tel", "kn": "kan", "bn": "ben"}.get(code, code)
if want not in have: print(f"note: no tesseract data for {code}; reading as English")
langs = "+".join(dict.fromkeys(l for l in (want, "eng") if l in have))

with tempfile.TemporaryDirectory() as tmp:
    png = f"{tmp}/in.png"
    if src.lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv")):
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", str(at), "-i", src, "-frames:v", "1", png], check=True)
        if not os.path.exists(png): sys.exit(f"no frame at {at}s in {src}")
    else: Image.open(src).convert("RGB").save(png)
    W, H = Image.open(png).size
    tsv = subprocess.run(["tesseract", png, "-", "-l", langs, "--psm", "11" if H > 3 * W else "3", "tsv"],
                         capture_output=True, text=True, check=True).stdout

lines = {}
for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
    if r["level"] != "5" or not r["text"].strip() or float(r["conf"]) < 30: continue
    x, y, w, h = (int(r[c]) for c in ("left", "top", "width", "height"))
    lines.setdefault((int(r["block_num"]), int(r["par_num"]), int(r["line_num"])), []).append((r["text"], (x, y, w, h), float(r["conf"]) / 100))


def union(boxes):
    x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x, y, max(b[0] + b[2] for b in boxes) - x, max(b[1] + b[3] for b in boxes) - y]


# a phrase is matched along one paragraph (never across columns) and gives one box per line it covers
pars = {}
for key in sorted(lines): pars.setdefault(key[:2], []).append(lines[key])
found = {}
for ph in finds:
    pat = r"\s+".join(re.escape(p).replace(r"\-", r"-\s*") for p in ph.split())
    hits = []
    for par in pars.values():
        flat, spans = "", []
        for n, words in enumerate(par):
            for text, box, _ in words:
                spans.append((len(flat), len(flat) + len(text), n, box)); flat += text + " "
        for m in re.finditer(pat, flat, re.I):
            rows = {}
            for s, e, n, box in spans:
                if s < m.end() and e > m.start(): rows.setdefault(n, []).append(box)
            if rows and len(hits) < 6: hits.append([union(b) for b in rows.values()])
    found[ph] = hits

L = [dict(text=" ".join(w[0] for w in ws), rect=union([w[1] for w in ws]), conf=round(sum(w[2] for w in ws) / len(ws), 3))
     for ws in lines.values()]
L.sort(key=lambda l: (l["rect"][1], l["rect"][0]))
json.dump({"source": src, "at": at, "size": [W, H], "lines": L, "finds": found}, open(out, "w"), indent=1, ensure_ascii=False)
print(f"{len(L)} lines read from {os.path.basename(src)} ({W}x{H})")
for k, v in found.items(): print(f'  find "{k}":', ", ".join(f"{len(h)} line(s)" for h in v) or "NOT FOUND")
