"""audio <video> <out.wav> <out env.txt>
The voice as a 48 kHz mono 16-bit WAV plus an RMS envelope (10 ms windows, dBFS, one value per line).
REELS_MIC=left|right|mix picks the channel (default mix). Linux version of audio.swift."""
import os, sys, wave
import numpy as np
from media import SR, read_voice

if len(sys.argv) < 4: sys.exit(__doc__)
x = read_voice(sys.argv[1], os.environ.get("REELS_MIC", "mix").lower())
if not len(x): sys.exit("the audio track is empty")
with wave.open(sys.argv[2], "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((np.clip(x, -1, 1) * 32767).round().astype("<i2").tobytes())
win = SR // 100
n = len(x) // win
rms = np.mean(x[:n * win].reshape(n, win).astype(np.float64) ** 2, axis=1)
with open(sys.argv[3], "w") as f:
    f.writelines(f"{v:.1f}\n" for v in 10 * np.log10(rms + 1e-12))
print(f"{len(x) / SR:.1f}s, peak {20 * np.log10(np.abs(x).max() + 1e-9):.1f} dBFS")
