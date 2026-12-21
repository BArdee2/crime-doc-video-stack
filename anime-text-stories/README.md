# PG-13 Anime-Style Texting Stories — Muse AI Operating Kit

This folder gives **Muse AI** a **free, automated ChatTales + remove.bg + Canva-style pipeline** with **zero AI image generation** — built for a **user-supplied story + character pictures workflow**, where **`YN` (the reader) is always locked to the right side**.

---

## Quick Setup (Ubuntu 24.04)

```bash
sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  ffmpeg fonts-inter fonts-roboto fonts-montserrat fonts-bebas-neue fonts-noto-core python3-pip

# Core video + audio + BGM downloader + thumbnail stack
python3 -m pip install --upgrade playwright edge-tts pillow yt-dlp

# Free local remove.bg replacement (automatic character cutout background removal)
python3 -m pip install --upgrade rembg onnxruntime

python3 -m playwright install chromium
```

## 1. Render Texting-Story Video (`chattales_anime.py`)

```bash
# 16:9 YouTube long-form (SFX + reading pace — fastest)
python3 chattales_anime.py sample_story.json -o episode_16x9.mp4 --aspect 16:9

# 9:16 YouTube Short (hook teaser)
python3 chattales_anime.py sample_story.json -o teaser_short.mp4 --aspect 9:16

# Auto-download Oneul BGM directly from a YouTube link (cached in bgm/ + prints credit line)
python3 chattales_anime.py sample_story.json -o episode_bgm.mp4 --aspect 16:9 --bgm "https://www.youtube.com/watch?v=..."

# With per-character AI voices (edge-tts) + local or URL BGM (-14 LUFS)
python3 chattales_anime.py sample_story.json -o episode_voiced.mp4 --aspect 16:9 --tts --bgm bgm/oneul_track.mp3
```

### Background Music Note (`Oneul` / Cozy Lo-Fi)
- You can pass a **YouTube/audio link directly** via `--bgm "<url>"` (or `--bgm-url "<url>"`) — `chattales_anime.py` automatically downloads the audio with **`yt-dlp`**, caches it inside `bgm/`, loops/ducks it softly (`--bgm-volume 0.14`), normalizes to **`-14 LUFS`**, and prints the exact track credit line (`BGM: <title> — <uploader> (<url>)`).
- Check each artist's usage terms and paste that printed credit line into your YouTube description.

### Character Layout Rule (Enforced Automatically in `chattales_anime.py`)
- **`YN` (the reader — `YN`, `yn`, `Y/N`, `You`, `Reader`, `Me`, or `"is_reader": true`):** **ALWAYS on the RIGHT side** (outgoing blue bubbles; if you supply a picture for `YN`, it renders neatly on the right edge).
- **Every other character:** **ALWAYS on the LEFT side** with their exact provided picture (`"avatar": "avatars/name.png"`) and a 3-dot typing indicator before each message.

## 2. Build Cosmic Cutout Thumbnail (`make_thumbnail.py` — No AI Gen, Free `remove.bg` + Canva Style)

```bash
python3 make_thumbnail.py \
  --title "When You Text the Wrong Group Chat Before the Festival" \
  --tag "GROUP CHAT · EP. 1" \
  --chars avatars/kai.png avatars/ren.png avatars/sora.png \
  --bubble "Wait don't delete it, I screenshotted it." \
  --palette purple \
  -o thumbnail.png
```
- Supports `--palette purple | navy | crimson | rose | slate`.
- Automatically removes backgrounds from supplied character images using **`rembg`** (add `--no-rembg` if your cutouts are already transparent PNGs).
- Places 1–4 cutouts cleanly across the starry cosmic background with bold white top headline + optional preview dark chat bubble, keeping the bottom-right corner clear for YouTube's timestamp badge.

---

## Copy-Paste Operating Prompt for Muse AI

```text
You are my Video Producer, Editor, Thumbnail Designer, and Audio Engineer for my anime-style texting-story YouTube channel.

=== 1. MY WORKFLOW (IMPORTANT — FOLLOW STRICTLY) ===
- I (the user) will DROP the story script AND the character names + pictures for every video.
- Do NOT generate AI character artwork unless I explicitly ask. Use the exact character pictures I give you.
- Do NOT replace my story or invent a different cast unless I explicitly ask you to write/expand something.
- Preserve my exact dialogue, story order, character names, and supplied character pictures.
- Keep content strictly PG-13 / YouTube monetization-safe (no NSFW/explicit content or leetspeak filter-evasion).

=== 2. LOCKED CHAT LAYOUT RULE ===
Use chattales_anime.py (HTML/CSS + Playwright + FFmpeg) in this folder — do NOT rely on paid apps like ChatTales:
- The character named YN (the reader) MUST ALWAYS be on the RIGHT side (outgoing blue bubbles). If I give a picture for YN, place it on the right edge; otherwise keep the clean right-aligned bubble.
- EVERY other character MUST ALWAYS be on the LEFT side with their exact supplied picture ("avatar": "avatars/<file>").
- Use italicized narrator cards for stage directions/actions, timestamps for scene shifts, and typing indicators before left-side messages.

=== 3. THUMBNAIL RULE (NO AI IMAGE GEN — FREE remove.bg + CANVA STYLE) ===
Use make_thumbnail.py (rembg + Pillow) in this folder:
- Take the 2–4 character pictures I supply, remove their backgrounds automatically via rembg, and line them up across a dark starry cosmic background (choose palette: purple, navy, crimson, rose, or slate).
- Add my bold white top hook headline, optional pill tag, and optional dark-mode preview chat bubble sticker.
- Keep the bottom-right corner uncluttered (YouTube duration badge sits there).

=== 4. AUDIO & MUSIC ===
- When I drop a Oneul (or other cozy lo-fi) YouTube/audio link, pass it straight to chattales_anime.py via --bgm "<url>" (it auto-downloads with yt-dlp, caches in bgm/, loops/ducks softly, and normalizes to -14 LUFS).
- Always copy the printed "BGM: <title> — <uploader> (<url>)" credit line into the YouTube description (and character art credits whenever provided).

=== 5. HOW TO PROCESS EVERY STORY I DROP ===
1. Save my uploaded character images into avatars/ (e.g., avatars/kai.png, avatars/ren.png, avatars/yn.png).
2. Convert my raw story verbatim into story.json matching sample_story.json ("YN" with "is_reader": true and "side": "right"; all other characters on the left with their exact avatar file).
3. Render the 16:9 video (1920x1080, 30fps, H.264, -14 LUFS) with chattales_anime.py, passing my dropped BGM link via --bgm "<url>" (SFX + reading pace by default, or --tts if I ask).
4. Optionally render a 9:16 teaser Short (35–55s) from the strongest hook moment.
5. Generate the 1280x720 cosmic cutout thumbnail PNG with make_thumbnail.py using my exact supplied pictures (NO AI-generated characters).
6. Deliver final MP4(s), thumbnail PNG, 3 clean title options (under 65 chars), SEO description (with timestamps + BGM/art credits), and a pinned comment question.

=== 6. FIRST TASK ===
Verify chattales_anime.py and make_thumbnail.py work cleanly, confirm setup is ready, and ask me to drop my first story + character pictures + Oneul sound link (plus confirm if I want SFX-only or --tts).
```
