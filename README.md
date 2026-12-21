# True Crime Documentary Video Stack — Setup Guide for Muse AI

This document gives **Muse AI** everything needed to install and verify a complete **long-form (16:9) AI-narrated true crime documentary** video production pipeline on Ubuntu 24.04 (CPU or GPU).

---

## Copy-Paste Prompt for Muse AI

```text
Please install and verify the complete long-form (16:9) AI-narrated YouTube true crime documentary video pipeline on this Ubuntu 24.04 Linux machine:

1. System packages (apt-get):
   blender, ffmpeg, imagemagick, inkscape, sox, xvfb, libgl1-mesa-dri,
   fonts-inter, fonts-roboto, fonts-montserrat, fonts-bebas-neue,
   fonts-lato, fonts-open-sans, fonts-noto-core, fonts-liberation

   (Also install python3-pip, curl, and Node.js 22 / npm if not already present.)

2. Python packages (pip):
   edge-tts, faster-whisper, pydub, soundfile, numpy,
   opencv-python-headless, matplotlib, pillow, playwright, yt-dlp

   Then run: python3 -m playwright install chromium

3. Optional extra true-crime fonts (from Google Fonts):
   - Special Elite (typewriter / police case-file labels)
   - Oswald (condensed headline cards)
   - Playfair Display (newspaper clippings & editorial quotes)

4. Optional motion-graphics project setup (when creating a video project):
   Initialize a Remotion project (remotion, @remotion/cli, react, react-dom)
   for animated timelines, evidence-board callouts, highlighted documents,
   and lower thirds at 1920x1080 30fps.

5. Verify the install:
   - blender --version && blender --background --python-expr "import bpy; print(bpy.app.version_string)"
   - ffmpeg -version
   - python3 -c "import edge_tts, faster_whisper, pydub, soundfile, numpy, cv2, matplotlib, PIL, playwright, yt_dlp; print('All Python packages OK')"
   - fc-list : family | grep -iE "Inter|Roboto|Montserrat|Bebas|Lato|Open Sans" | sort -u

6. Target workflow for the true crime documentary niche:
   - Aspect ratio / export: 16:9, 1920x1080 (or 4K), 30fps, H.264 (yuv420p), AAC 48kHz.
   - Audio mastering: Normalize final mix to -14 LUFS for YouTube; duck moody ambient music under narration; layer subtle SFX (typewriter clicks, paper rustles, low bass hits, camera shutters).
   - Voiceover: Use edge-tts (measured documentary voice) or a user-provided ElevenLabs / OpenAI TTS API key (never hardcoded).
   - Timing & captions: Generate accurate .srt and word-level timestamps with faster-whisper so cuts, zooms, highlighted quotes, and reveals lock to narration beats.
   - Visual style: Moody dark color grade, subtle film grain/vignette, Ken Burns pans/zooms on archival photos & newspaper clippings, redacted-text/document highlight animations, date/location lower thirds, and short Blender 3D hero shots (maps, evidence boards, room/location blockouts, title cards). Use xvfb-run for headless Blender EEVEE renders if no GPU is available.
   - Quality & compliance: Do not fabricate evidence or present AI-generated reenactments as real archival footage. Keep visuals compliant with YouTube monetization guidelines (no gratuitous graphic violence). Use royalty-free/licensed music, SFX, and footage.
```

---

## Automated Install Script (`setup_crime_doc_stack.sh`)

```bash
#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. Installing system packages (Ubuntu 24.04) ==="
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  blender \
  ffmpeg \
  imagemagick \
  inkscape \
  sox \
  xvfb \
  libgl1-mesa-dri \
  fonts-inter \
  fonts-roboto \
  fonts-montserrat \
  fonts-bebas-neue \
  fonts-lato \
  fonts-open-sans \
  fonts-noto-core \
  fonts-liberation \
  python3-pip \
  curl

echo "=== 2. Installing Python packages ==="
python3 -m pip install --upgrade \
  edge-tts \
  faster-whisper \
  pydub \
  soundfile \
  numpy \
  opencv-python-headless \
  matplotlib \
  pillow \
  playwright \
  yt-dlp

echo "=== 3. Installing Playwright Chromium ==="
python3 -m playwright install chromium

echo "=== 4. Verifying installation ==="
echo "Blender: $(blender --version | head -n 1)"
blender --background --python-expr "import bpy; print('bpy OK:', bpy.app.version_string)" >/dev/null
echo "FFmpeg:  $(ffmpeg -version | head -n 1)"
echo "SoX:     $(sox --version | head -n 1)"
echo "yt-dlp:  $(yt-dlp --version)"
python3 -c "
import edge_tts, faster_whisper, pydub, soundfile, numpy, cv2, matplotlib, PIL, playwright, yt_dlp
print('Python stack OK')
"
echo "Installed documentary fonts:"
fc-list : family | grep -iE "Inter|Roboto|Montserrat|Bebas|Lato|Open Sans" | sort -u || true

echo "=== Done! Crime documentary video stack is ready. ==="
```

---

## Optional Per-Project Remotion Setup (Node.js)

If Muse AI also builds animated timelines, highlighted articles, and evidence-board graphics in React/Remotion:

```bash
mkdir -p crime-doc-motion && cd crime-doc-motion
npm init -y
npm install remotion @remotion/cli react react-dom
```

---

## Recommended Crime Documentary Standards

| Element | Recommended Setting |
|---|---|
| Format | 16:9, `1920x1080` (or `3840x2160`), `30fps` |
| Codec | `libx264`, `-pix_fmt yuv420p`, `-crf 18`, AAC `48kHz` `192kbps` |
| Loudness | `-14 LUFS` integrated, `-1.0 dBTP` true peak (YouTube standard) |
| Narration | Free: `edge-tts` · Studio: ElevenLabs or OpenAI TTS API |
| Captions | `faster-whisper` word-level timestamps + `.srt` export |
| Typography | `Bebas Neue` (chapters), `Montserrat` (titles), `Inter`/`Roboto` (lower thirds & subtitles), `Special Elite` (case files, optional), `Playfair Display` (press clippings, optional) |
| 3D / Hero Shots | Blender 4.x (`xvfb-run` if using EEVEE on a CPU-only machine; Cycles works headlessly on CPU) |
| Policy Safety | Clearly distinguish reconstructions from real archival media; avoid graphic violence; use licensed/royalty-free audio & footage |
