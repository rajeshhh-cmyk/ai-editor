"""Shared helpers for the Linux tools: locate ffmpeg and decode a source's voice channel."""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import FFMPEG, FFPROBE

SR = 48000


def probe(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode: sys.exit(f"can't read {path}: {r.stderr.strip()}")
    return json.loads(r.stdout)


def read_voice(path, mic="mix"):
    """the voice as mono float32 at 48 kHz, on the source's own clock (a late audio start is padded with silence)"""
    import numpy as np
    a = next((s for s in probe(path)["streams"] if s["codec_type"] == "audio"), None)
    if a is None: sys.exit(f"{path} has no audio track")
    af = "aresample=48000:async=1:first_pts=0"
    if int(a.get("channels", 1)) >= 2:
        pan = {"left": "c0", "right": "c1"}.get(mic)
        # more than two channels: let ffmpeg fold them to stereo first, as a player would
        af += ",aformat=channel_layouts=stereo,pan=mono|c0=" + (pan or "0.5*c0+0.5*c1")
    r = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-map", "0:a:0", "-af", af, "-f", "f32le", "-ac", "1", "-"],
                       capture_output=True)
    if r.returncode: sys.exit(f"audio decode failed: {r.stderr.decode()[-800:]}")
    return np.frombuffer(r.stdout, dtype=np.float32)
