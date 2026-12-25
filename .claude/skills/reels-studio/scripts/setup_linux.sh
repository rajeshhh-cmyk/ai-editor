#!/bin/bash
# setup_linux.sh: the Linux half of setup.sh (which calls it). Safe to run again: it skips what's already there.
# Needs Node 18+ and Python 3.10+. As root on Debian/Ubuntu it also installs the missing system packages.
#   REELS_WHISPER   speech model to download (default large-v3-turbo, 1.6 GB)
#   CHROME          a chrome-headless-shell or Chrome binary to render with
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
RH="${REELS_HOME:-$HOME/reels-studio}"
GFX="${REELS_GFX:-$RH/_graphics}"
TOOLS="${REELS_TOOLS:-$RH/tools}"

need() { command -v "$1" >/dev/null || { echo "missing $1: $2"; exit 1; }; }
need node "install Node 18 or newer (nodejs.org)"
need python3 "install Python 3.10 or newer"
mkdir -p "$RH/projects" "$RH/out" "$RH/_sound/sfx" "$GFX/_library/logos" "$GFX/_library/gifs" "$GFX/bin" "$TOOLS"
ln -sfn "$SKILL" "$RH/skill"

# system packages: ffmpeg, text recognition, and fonts for Marathi/Hindi captions
PKGS=()
command -v ffmpeg >/dev/null || PKGS+=(ffmpeg)
{ command -v tesseract >/dev/null && tesseract --list-langs | grep -x mar >/dev/null; } || PKGS+=(tesseract-ocr tesseract-ocr-mar tesseract-ocr-hin)
fc-list 2>/dev/null | grep "Noto Sans Devanagari" >/dev/null || PKGS+=(fontconfig fonts-noto-core)
fc-list 2>/dev/null | grep "Liberation Sans" >/dev/null || PKGS+=(fonts-liberation)
if [ ${#PKGS[@]} -gt 0 ]; then
  if [ "$(id -u)" = 0 ] && command -v apt-get >/dev/null; then
    echo "installing ${PKGS[*]}…"
    apt-get update -qq || true
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "${PKGS[@]}" >/dev/null
  else
    echo "note: missing system packages. Run: sudo apt-get install ${PKGS[*]}"
  fi
fi

# HyperFrames, plus local copies of GSAP and Simple Icons so a build needs no CDN
if [ ! -f "$GFX/node_modules/hyperframes/bin/hyperframes.mjs" ] || [ ! -d "$GFX/node_modules/gsap" ] || [ ! -d "$GFX/node_modules/simple-icons" ]; then
  echo "installing HyperFrames into $GFX…"
  ( cd "$GFX" && { [ -f package.json ] || npm init -y >/dev/null; } && npm install --no-fund --no-audit --loglevel=error hyperframes@^0.8.145 gsap@3.14.2 simple-icons )
fi
for b in ffmpeg ffprobe; do
  p="$(command -v $b || true)"
  if [ -n "$p" ]; then ln -sfn "$p" "$GFX/bin/$b"; else echo "missing $b: install ffmpeg"; exit 1; fi
done

# the browser: headless shell renders fastest. Use one that's already here, else let HyperFrames fetch its own.
if [ -z "${CHROME:-}" ]; then
  CHROME="$(ls -d /opt/pw-browsers/chromium_headless_shell-*/chrome-*/chrome-headless-shell "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/chrome-*/chrome-headless-shell \
    "$HOME"/.cache/hyperframes/chrome/chrome-headless-shell/*/*/chrome-headless-shell 2>/dev/null | tail -1 || true)"
fi
if [ -n "$CHROME" ]; then ln -sfn "$CHROME" "$GFX/bin/chrome"
else node "$GFX/node_modules/hyperframes/bin/hyperframes.mjs" browser ensure || echo "note: no Chrome yet; set CHROME=/path/to/chrome and run setup again"; fi

# the tools: same names and arguments as the Swift ones on macOS
if ! "$RH/venv/bin/python" -c "import faster_whisper, scipy, PIL" 2>/dev/null; then
  echo "installing the Python packages…"
  python3 -m venv "$RH/venv" || { echo "python venv failed (Debian/Ubuntu: apt-get install python3-venv)"; exit 1; }
  "$RH/venv/bin/pip" install -q --disable-pip-version-check faster-whisper numpy scipy pillow
fi
for t in audio stt2 render_reel vgrid ocr; do
  printf '#!/bin/bash\nexport REELS_HOME="${REELS_HOME:-%s}"\nexec "%s/venv/bin/python" "%s/scripts/linux/%s.py" "$@"\n' "$RH" "$RH" "$SKILL" "$t" > "$TOOLS/$t"
done
cat > "$TOOLS/hf" <<EOF
#!/bin/bash
# HyperFrames with this install's ffmpeg and Chrome; usage reporting off
export PATH="$GFX/bin:\$PATH" HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
[ -x "$GFX/bin/chrome" ] && export HYPERFRAMES_BROWSER_PATH="\${HYPERFRAMES_BROWSER_PATH:-\$(readlink -f "$GFX/bin/chrome")}"
exec node "$GFX/node_modules/hyperframes/bin/hyperframes.mjs" "\$@"
EOF
chmod +x "$TOOLS"/*
"$TOOLS/stt2" --download

echo
echo "ready."
echo "  workspace  $RH  (projects/, out/, _sound/sfx/)"
echo "  graphics   $GFX"
echo "  tools      $TOOLS  (audio, stt2, render_reel, vgrid, ocr, hf)"
[ -n "$(ls "$RH/_sound/sfx" 2>/dev/null | grep -i '\.wav$' || true)" ] || \
  echo "  sounds     none yet: reels use built-in synth effects until you add files (reference/sound.md)"
