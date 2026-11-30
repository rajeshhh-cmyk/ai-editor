"""Edit plan for C2215 ("Cesarean section के बाद ये 4 गलती") -> work/edit.json.

Sections list source ranges (seconds in the raw clip) with hand-corrected caption chunks
(text, source start time). Range edges are snapped to the speech energy and internal pauses
are tightened, like the reference's fast jump-cut rhythm.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WK = os.path.join(ROOT, "work")
THR = -38.0
MAX_GAP = 0.30   # pauses longer than this are cut down
PAD = 0.10       # breath kept either side of a cut

import importlib, sys
PLAN_NAME = sys.argv[1] if len(sys.argv) > 1 else "c2215"
P = importlib.import_module(f"plans.{PLAN_NAME}")
B, R = "black", "red"
BROLL, SPLIT_FRAC, SECTIONS, END_TAIL = P.BROLL, P.SPLIT_FRAC, P.SECTIONS, P.END_TAIL
DB = np.load(os.path.join(ROOT, P.DB))
THR = getattr(P, "THR", -38.0)


def speech(t0, t1):
    i0, i1 = int(t0 * 100), int(t1 * 100)
    return DB[i0:i1] > THR


def split_range(s, e):
    """Snap to speech and cut internal pauses > MAX_GAP. Returns list of [s,e]."""
    sp = speech(s, e)
    idx = np.where(sp)[0]
    if len(idx) == 0:
        return [[s, e]]
    first, last = idx[0], idx[-1]
    out, cur = [], first
    run_start = None
    for i in range(first, last + 1):
        if not sp[i]:
            if run_start is None:
                run_start = i
        else:
            if run_start is not None and (i - run_start) / 100 > MAX_GAP:
                out.append([cur, run_start])
                cur = i
            run_start = None
    out.append([cur, last + 1])
    res = []
    for j, (a, b) in enumerate(out):
        # keep the hand-picked outer edges (quiet sibilant onsets/tails); only tighten inner pauses
        a_t = s if j == 0 else s + a / 100 - PAD - 0.04
        b_t = e if j == len(out) - 1 else s + b / 100 + PAD
        res.append([a_t, b_t])
    return res


def shots(a, b, cap_times, max_len=3.2):
    """Split a continuous piece into punch-in shots at caption boundaries (no time removed)."""
    cuts = [t for t in cap_times if a + 1.2 < t < b - 1.0]
    pieces, cur = [], a
    for t in cuts:
        if t - cur >= 1.4 and (b - cur) > max_len:
            pieces.append([cur, t]); cur = t
    pieces.append([cur, b])
    return pieces


def main():
    segs, caps, cards, flashes, brolls, modes = [], [], [], [], [], []
    t_out = 0.0
    mapping = []  # (src_s, src_e, out_s)
    for sec in SECTIONS:
        sec_t0 = t_out
        cap_src = [t for _, t in sec["caps"]]
        pieces = []
        for rs, re_ in sec["ranges"]:
            for a0, b0 in split_range(rs, re_):
                if b0 - a0 >= 0.12:
                    pieces += shots(a0, b0, cap_src)
        sec_len = sum(b - a for a, b in pieces)
        frac = SPLIT_FRAC.get(sec["name"], 0.6)
        # split-screen (B-roll top + card) for the first part, ending on a shot boundary
        target = sec_len * frac
        acc, n_split = 0.0, 0
        for a, b in pieces:
            if acc >= target - 0.3 or (frac < 1 and sec_len - acc < 2.5):
                break
            acc += b - a; n_split += 1
        if frac < 1 and n_split == len(pieces):
            n_split -= 1
        toggle = 0
        for k, (a, b) in enumerate(pieces):
            if k < n_split:
                z = "split" if k % 2 == 0 else "splitc"
            elif sec.get("zoom"):
                z = sec["zoom"]
            else:
                z = "wide" if toggle % 2 else "close"; toggle += 1
            segs.append({"s": round(a, 3), "e": round(b, 3), "z": z})
            mapping.append((a, b, t_out))
            t_out += b - a
            if k == n_split - 1:
                split_t1 = t_out
        sec_t1 = t_out
        split_t1 = split_t1 if n_split else sec_t0
        # captions: map source time -> output time
        def m(ts):
            for a, b, o in mapping:
                if a - 0.001 <= ts < b:
                    return o + ts - a
            nxt = [o for a, b, o in mapping if a >= ts]
            return min(nxt) if nxt else t_out
        times = [max(sec_t0, m(t)) for _, t in sec["caps"]]
        for i, (txt, _) in enumerate(sec["caps"]):
            c0 = times[i]
            c1 = times[i + 1] if i + 1 < len(times) else sec_t1
            if c1 - c0 > 0.05:
                caps.append({"t0": round(c0, 3), "t1": round(c1, 3), "text": txt})
        if n_split:
            modes.append({"t0": round(sec_t0, 3), "t1": round(split_t1, 3)})
            clips = BROLL[sec["name"]]
            dur = (split_t1 - sec_t0) / len(clips)
            brolls.append({"t0": round(sec_t0, 3), "t1": round(split_t1, 3),
                           "clips": [{"file": f, "ss": ss, "fy": fy, "trim": tr, "t0": round(sec_t0 + i * dur, 3),
                                      "t1": round(sec_t0 + (i + 1) * dur, 3)} for i, (f, ss, fy, tr) in enumerate(clips)]})
            if sec["card"]:
                cards.append(dict(sec["card"], t0=round(sec_t0 + (0.0 if sec["name"] == "hook" else 0.12), 3),
                                  t1=round(split_t1, 3)))
        if not n_split and sec.get("card"):
            cards.append(dict(sec["card"], t0=round(sec_t0, 3), t1=round(sec_t1, 3), y=sec.get("card_y", 235)))
        if sec["name"] != "hook":
            flashes.append(round(sec_t0, 3))
    end_t0 = t_out
    phone_window = None
    for c in caps:
        if getattr(P, "PHONE_CAP", None) and P.PHONE_CAP in c["text"]:
            phone_window = [c["t0"], end_t0]
    tail = {"s": END_TAIL[0], "e": END_TAIL[1], "z": "wide"}
    if len(END_TAIL) > 2:
        tail["hold"] = END_TAIL[2]
    segs.append(tail)
    t_out += END_TAIL[1] - END_TAIL[0] + tail.get("hold", 0)
    ed = {"segments": segs, "captions": caps, "cards": cards, "flashes": flashes[:-1],  # no flash into CTA
          "split": modes, "broll": brolls, "raw": P.RAW, "hook_split_bg": P.HOOK_SPLIT_BG,
          "brand": getattr(P, "BRAND", None), "phone_window": phone_window,
          "end": {"t0": round(end_t0, 3), "dur": round(t_out - end_t0, 3)},
          "framing": getattr(P, "FRAMING", None),
          "caption_y": getattr(P, "CAPTION_Y", None)}
    json.dump(ed, open(os.path.join(WK, "edit.json"), "w"), ensure_ascii=False, indent=1)
    print(f"segments={len(segs)} total={t_out:.2f}s speech={end_t0:.2f}s cards={len(cards)} caps={len(caps)}")
    for b in brolls:
        print("split", b["t0"], b["t1"], [c["file"][:14] for c in b["clips"]])
    print("flashes", ed["flashes"])


if __name__ == "__main__":
    main()
