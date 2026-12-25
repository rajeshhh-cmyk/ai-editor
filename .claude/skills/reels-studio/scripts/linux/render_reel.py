"""render_reel <source video> <edl.json> <out.mp4> <reel dir> [audio]
Builds the reel's edited, loudness-processed audio (<reel dir>/edit_audio.wav, with the SFX bus from plan.json) and the
base footage (the cut, upright, at the source's shape) that the HyperFrames composition crops and animates.
"audio" as the last argument rebuilds only the audio. The voice channel is REELS_MIC=left|right|mix, else the "mic" that
ingest.py wrote to source.json. Linux version of render_reel.swift: same cuts, fades, DSP settings and SFX rules."""
import glob, json, math, os, subprocess, sys, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.ndimage import minimum_filter1d
from scipy.signal import lfilter
from media import FFMPEG, SR, probe, read_voice
from paths import SFX, source_info, work_of

if len(sys.argv) < 5: sys.exit(__doc__)
SRC, OUT, RD = sys.argv[1], sys.argv[3], sys.argv[4]
AUDIO_ONLY = sys.argv[5:6] == ["audio"]
SEGS = json.load(open(sys.argv[2]))["segments"]
PLAN = json.load(open(f"{RD}/plan.json")) if os.path.exists(f"{RD}/plan.json") else {}
MIC = (os.environ.get("REELS_MIC") or source_info(work_of(RD)).get("mic") or "mix").lower()
FR = 1001 / 30000
SPF = SR * FR                                   # 1601.6 samples per frame


# ---------- DSP ----------
def lufs(x):
    """BS.1770 integrated loudness, for mono that will play on both channels"""
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y)
    step = SR // 10
    n = len(y) // step
    if n < 4: return -70.0
    sq = np.mean(y[:n * step].reshape(n, step) ** 2, axis=1)
    z = (sq[:-3] + sq[1:-2] + sq[2:-1] + sq[3:]) / 4 * 2
    L = lambda v: -0.691 + 10 * np.log10(v + 1e-20)
    z = z[L(z) > -70]
    if not len(z): return -70.0
    return float(L(np.mean(z[L(z) > L(np.mean(z)) - 10])))


def highpass(x, f=80):
    w, q = 2 * math.pi * f / SR, 0.7071
    al, c = math.sin(w) / (2 * q), math.cos(w)
    return lfilter([(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al], x)


def compress(x, thr=-26.0, ratio=3.0, knee=6.0):
    k = lambda s: math.exp(-1 / (s * SR))
    det, att, rel = k(0.010), k(0.005), k(0.120)
    over = 10 * np.log10(lfilter([1 - det], [1, -det], x * x) + 1e-12) - thr
    slope = 1 - 1 / ratio
    target = np.where(over > knee / 2, -over * slope,
                      np.where(over > -knee / 2, -slope * (over + knee / 2) ** 2 / (2 * knee), 0.0))
    gr, g = np.empty(len(x)), 0.0
    for i, t in enumerate(target.tolist()):
        c = att if t < g else rel
        g = c * g + (1 - c) * t
        gr[i] = g
    return x * 10 ** (gr / 20)


def limit(x, db=-1.5):
    """5 ms lookahead peak limiter"""
    ceil, look, rel = 10 ** (db / 20), int(0.005 * SR), 1 - math.exp(-1 / (0.060 * SR))
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x), 1e-9))
    ahead = minimum_filter1d(np.append(need, np.ones(look)), look + 1, origin=-(look // 2), mode="nearest")[:len(x)]
    h, r = np.empty(len(x)), 1.0
    for i, m in enumerate(ahead.tolist()):
        r = min(m, r + (1 - r) * rel)
        h[i] = r
    cs = np.concatenate([[0.0], np.cumsum(h)])
    i = np.arange(1, len(x) + 1)
    lo = np.maximum(0, i - look)
    return np.clip(x * (cs[i] - cs[lo]) / (i - lo), -ceil, ceil)


# ---------- SFX: library samples, or a built-in synth for a kind the library lacks ----------
def band_noise(dur, fc, env, q=0.6):
    n = int(dur * SR)
    u = np.arange(n) / n
    f = (2 * np.sin(math.pi * np.minimum(fc(u), 9000) / SR)).tolist()
    noise = np.random.default_rng(7).uniform(-1, 1, n).tolist()
    low = band = 0.0
    o = np.empty(n)
    for i in range(n):
        low += f[i] * band
        band += f[i] * (noise[i] - low - q * band)
        o[i] = band
    return o * env(u)


def synth(kind):
    pi, sin, exp = math.pi, np.sin, np.exp
    hump = lambda u: np.maximum(sin(pi * u), 0)
    t = lambda d: np.arange(int(d * SR)) / SR
    noise = lambda n: np.random.default_rng(11).uniform(-1, 1, n)
    if kind == "whoosh": o = band_noise(.46, lambda u: 350 + 3400 * hump(u) ** 1.4, lambda u: hump(np.minimum(1, u * 1.15)) ** 2.4)
    elif kind == "swish": o = band_noise(.22, lambda u: 1400 + 5200 * hump(u), lambda u: hump(u) ** 2, .9)
    elif kind == "riser": o = band_noise(.95, lambda u: 300 + 4200 * u * u, lambda u: u ** 2.2 * (1 - np.maximum(0, (u - .93) * 14)))
    elif kind == "marker": o = band_noise(.38, lambda u: 2600 + 900 * hump(u), lambda u: hump(u) ** .8, 1.4)
    elif kind == "scribble": o = band_noise(.55, lambda u: 1900 + 1500 * sin(9 * pi * u), lambda u: hump(u) ** .7 * (.6 + .4 * sin(14 * pi * u)), 1.2)
    elif kind == "pop":
        x = t(.12); o = sin(np.cumsum(2 * pi * (280 + 900 * exp(-x / .018)) / SR)) * exp(-x / .028)
        o[:90] += noise(90) * .35 * (1 - np.arange(90) / 90)
    elif kind == "tick": x = t(.03); o = sin(2 * pi * 2700 * x) * exp(-x / .005)
    elif kind == "ding":
        x = t(.55); o = (sin(2 * pi * 1320 * x) + .45 * sin(2 * pi * 1980 * x) + .2 * sin(2 * pi * 2640 * x)) * exp(-x / .16) * np.minimum(1, x / .002)
    elif kind == "impact":
        x = t(.75); o = sin(np.cumsum(2 * pi * (48 + 40 * exp(-x / .05)) / SR)) * exp(-x / .2)
        o += lfilter([.08], [1, -.92], noise(len(x))) * 2.5 * exp(-x / .04)
    elif kind == "shutter":
        x = t(.16); o = noise(len(x)) * (exp(-x / .006) + np.where(x > .07, exp(-(x - .07) / .008) * .8, 0))
    else: return np.zeros(0)
    return o / max(np.abs(o).max(), 1e-6)


def sample(path):
    if not os.path.exists(path): return None
    x = read_voice(path).astype(np.float64)
    pk = np.abs(x).max() if len(x) else 0
    return x / pk if pk > 1e-6 else None        # peak-normalised like the synth, so gains keep their meaning


def add_sfx(x):
    trim = json.load(open(f"{SFX}/levels.json")) if os.path.exists(f"{SFX}/levels.json") else {}
    lib = sorted(f for f in glob.glob(f"{SFX}/*") if f.lower().endswith(".wav") and not os.path.basename(f).startswith("._"))
    cache, turn, from_lib, stand = {}, {}, 0, set()
    events = PLAN.get("sfx", [])
    for ev in events:
        kind, path = ev.get("kind", ""), ev.get("file")
        if not path:
            files = [f for f in lib if os.path.basename(f) == f"{kind}.wav" or os.path.basename(f).startswith(f"{kind}-")]
            if files: path = files[turn.get(kind, 0) % len(files)]; turn[kind] = turn.get(kind, 0) + 1
        key = path or f"synth:{kind}"
        if key not in cache:
            s = sample(path) if path else None
            if path and s is None: print(f"  note: can't use {path}; built-in {kind} instead")
            cache[key] = (s if s is not None else synth(kind), s is not None)
        buf, real = cache[key]
        from_lib += real
        if not real: stand.add(kind)
        at = int(ev["t"] * SR)
        n = min(len(buf), len(x) - at)
        if n > 0: x[at:at + n] += buf[:n] * 10 ** ((ev.get("gain", -26) + trim.get(kind, 0)) / 20)
    print(f"sfx mixed: {len(events)} events, {from_lib} from the library"
          + (f"; built-in synth for {', '.join(sorted(stand))} (add files to {SFX} to replace them)" if stand else ""))


# ---------- 1. audio ----------
def build_audio():
    print(f"reading audio (mic: {MIC})…", flush=True)
    mic = read_voice(SRC, MIC)
    parts, cum, fi, fo = [], 0, int(0.006 * SR), int(0.025 * SR)
    for s, e in SEGS:                           # short fades at every cut; lengths follow the frame grid exactly
        n = round((cum + e - s) * SPF) - round(cum * SPF)
        c = mic[round(s * SPF):round(s * SPF) + n].astype(np.float64)
        c = np.pad(c, (0, n - len(c)))
        a, b = min(fi, n), min(fo, n)
        c[:a] *= np.arange(a) / fi
        c[n - b:] *= np.arange(b)[::-1] / fo
        parts.append(c); cum += e - s
    x = highpass(np.concatenate(parts))
    L0 = lufs(x)
    if L0 <= -69: sys.exit("the cut is silent: check the mic channel (REELS_MIC) and the source audio")
    print(f"edited audio: {len(x) / SR:.1f}s, loudness before: {L0:.1f} LUFS", flush=True)
    x = compress(x * 10 ** ((-20 - L0) / 20))
    x *= 10 ** ((-14 - lufs(x)) / 20)
    add_sfx(x)
    x = limit(x)
    n = min(len(x), int((0.8 if PLAN.get("fade") else 0.06) * SR))
    x[len(x) - n:] *= np.arange(n)[::-1] / n
    print(f"loudness after: {lufs(x):.1f} LUFS, peak {20 * math.log10(np.abs(x).max()):.1f} dBFS")
    v = (np.repeat(x, 2) * 8388607).round().astype("<i4")
    with wave.open(f"{RD}/edit_audio.wav", "wb") as f:      # 24-bit, the voice on both channels
        f.setnchannels(2); f.setsampwidth(3); f.setframerate(SR)
        f.writeframes(v.view(np.uint8).reshape(-1, 4)[:, :3].tobytes())


# ---------- 2. base footage ----------
def build_video():
    v = next(s for s in probe(SRC)["streams"] if s["codec_type"] == "video")
    vf = []
    if v.get("color_transfer") in ("arib-std-b67", "smpte2084"):      # HDR phone footage: to normal-range colour
        print("HDR source: converting the colour to SDR")
        vf.append("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv")
    # as much detail as the tightest crop can show; more only slows Chrome down
    vf.append("scale='if(gt(iw,ih),-2,min(iw,1440))':'if(gt(iw,ih),min(ih,2160),-2)'")
    vf.append("tpad=stop=-1:stop_mode=clone,format=yuv420p")
    total = sum(e - s for s, e in SEGS)
    print(f"building the cut: {len(SEGS)} pieces, {total * FR:.1f}s…", flush=True)
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(OUT))) as tmp:
        def piece(k):
            s, e = SEGS[k]
            # open a little early and let the fps filter pick the frame nearest to the cut
            pre = min(0.25, s * FR)
            grid = f"fps=30000/1001:start_time={pre:.6f},setpts=PTS-STARTPTS"
            r = subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{s * FR - pre:.6f}", "-i", SRC, "-map", "0:v:0",
                                "-an", "-vf", ",".join([grid] + vf), "-frames:v", str(e - s), "-c:v", "libx264", "-preset", "veryfast",
                                "-crf", "16", "-g", "15", "-bf", "0", "-threads", "2", "-video_track_timescale", "30000",
                                f"{tmp}/{k:04d}.mp4"], capture_output=True, text=True)
            if r.returncode: raise SystemExit(f"cut {k} failed: {r.stderr[-800:]}")
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as ex: list(ex.map(piece, range(len(SEGS))))
        with open(f"{tmp}/list.txt", "w") as f: f.writelines(f"file '{k:04d}.mp4'\n" for k in range(len(SEGS)))
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-i", f"{tmp}/list.txt", "-c", "copy",
                        "-movflags", "+faststart", OUT], check=True)
    b = next(s for s in probe(OUT)["streams"] if s["codec_type"] == "video")
    if int(b["nb_frames"]) != total: sys.exit(f"base clip has {b['nb_frames']} frames, the cut needs {total}")
    print(f"base clip: {b['width']}x{b['height']}, {total} frames")


os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
build_audio()
if AUDIO_ONLY: print("audio written")
else: build_video()
