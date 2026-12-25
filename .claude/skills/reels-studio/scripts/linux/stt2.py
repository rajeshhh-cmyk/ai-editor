"""stt2 <in.wav> <out.jsonl> [maxSeconds]
Local word-level transcription with Whisper (faster-whisper, CPU or CUDA). One JSON line per word: {"s","e","w"}.
  REELS_LANG      the language, as a locale or a code (en-US default; mr-IN, hi-IN, es-ES ...)
  REELS_WHISPER   the model (default large-v3-turbo; "small" is quicker and less accurate, "large-v3" the reverse)
Linux version of stt2.swift. The audio never leaves the machine; only the model is downloaded, once."""
import json, os, sys

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")          # plain HTTPS download: works behind more firewalls
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
from media import read_voice

MODEL = os.environ.get("REELS_WHISPER", "large-v3-turbo")


def load():
    try:                      # already downloaded: no network needed
        return WhisperModel(MODEL, compute_type="int8", local_files_only=True)
    except Exception:
        print(f"downloading the {MODEL} speech model once…", flush=True)
        return WhisperModel(MODEL, compute_type="int8")


def main():
    if sys.argv[1:] == ["--download"]: load(); print("speech model ready"); return
    if len(sys.argv) < 3: sys.exit(__doc__)
    src, out = sys.argv[1:3]
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
    lang = os.environ.get("REELS_LANG", "en-US").replace("_", "-").split("-")[0].lower()
    model = load()
    if lang not in model.supported_languages:
        sys.exit(f"no transcriber for {lang!r}. Supported: {', '.join(sorted(model.supported_languages))}")
    audio = resample_poly(read_voice(src), 1, 3).astype("float32")      # 48 kHz -> the 16 kHz Whisper wants
    # no carry-over between windows: one bad window can't start a repetition loop
    segs, _ = model.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True, beam_size=5,
                               condition_on_previous_text=False)
    n = 0
    with open(out, "w", encoding="utf-8") as f:
        for s in segs:
            if s.start >= limit: break
            for w in s.words or []:
                if not w.word.strip(): continue
                f.write(json.dumps({"s": round(float(w.start), 3), "e": round(float(w.end), 3), "w": w.word.strip()},
                                   ensure_ascii=False) + "\n")
                n += 1
            print(f"at {s.end:.0f}s", flush=True)
    print("words:", n)


main()
