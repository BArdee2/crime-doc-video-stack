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
