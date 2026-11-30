"""Chunked Whisper transcription (avoids repetition loops). Usage: transcribe_chunks.py <name> <lang> <model> [chunk_s]"""
import sys, json, wave, numpy as np
from faster_whisper import WhisperModel
name, lang, model = sys.argv[1], sys.argv[2], sys.argv[3]
cs = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
w = wave.open(f"work/{name}16k.wav"); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
db = 20 * np.log10(np.sqrt(np.convolve(a ** 2, np.ones(1600) / 1600, "same")[::160] + 1e-12))
m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=4)
# chunk boundaries at quiet points near every cs seconds
n = len(a) / 16000; bounds = [0.0]
while bounds[-1] + cs < n - 3:
    t = bounds[-1] + cs; i0, i1 = int((t - 3) * 100), int((t + 3) * 100)
    bounds.append((i0 + int(np.argmin(db[i0:i1]))) / 100)
bounds.append(n)
out = []
for s, e in zip(bounds[:-1], bounds[1:]):
    segs, _ = m.transcribe(a[int(s * 16000):int(e * 16000)], language=lang, word_timestamps=True, beam_size=5,
                           condition_on_previous_text=False, temperature=0.0)
    for g in segs:
        out.append({"start": g.start + s, "end": g.end + s, "text": g.text,
                    "words": [{"s": x.start + s, "e": x.end + s, "w": x.word} for x in g.words]})
        print(f"[{name}] {g.start + s:7.2f}-{g.end + s:7.2f} {g.text}", flush=True)
json.dump(out, open(f"work/{name}_transcript.json", "w"), ensure_ascii=False, indent=1)
