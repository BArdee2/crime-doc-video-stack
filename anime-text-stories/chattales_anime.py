#!/usr/bin/env python3
"""
chattales_anime.py — Free, automated ChatTales-style texting-story video renderer.
Turns a JSON story script into a crisp 16:9 (YouTube) or 9:16 (Shorts) dark-mode
anime texting-story MP4 using Playwright (HTML/CSS) + FFmpeg.

Features:
- Sleek dark cosmic starry background + glassmorphic phone/chat UI
- Smooth 3-step slide/fade bubble entrance + animated 3-dot typing indicator
- Custom character avatars (image path) OR clean colored initial badges
- Narrator / bracketed action cards, timestamps, read receipts
- Built-in soft message pop SFX (synthesized locally — no external SFX required)
- Optional --tts using edge-tts (distinct voice per character)
- Optional --bgm music track mixed softly + normalized to -14 LUFS for YouTube

Dependencies:
  sudo apt-get install -y ffmpeg
  python3 -m pip install playwright edge-tts pillow yt-dlp
  python3 -m playwright install chromium

Usage:
  python3 chattales_anime.py sample_story.json -o output_16x9.mp4 --aspect 16:9
  python3 chattales_anime.py sample_story.json -o output_short.mp4 --aspect 9:16
  python3 chattales_anime.py sample_story.json -o output_bgm.mp4 --aspect 16:9 --bgm "https://www.youtube.com/watch?v=..."
  python3 chattales_anime.py sample_story.json -o output_voiced.mp4 --aspect 16:9 --tts --bgm lofi.mp3
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import json
import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path


def make_pop_wav(path: Path, freq_start: float = 520.0, freq_end: float = 820.0, duration: float = 0.085, volume: float = 0.16, sr: int = 44100) -> None:
    """Synthesize a clean, subtle iMessage-style pop SFX without external files."""
    n = int(sr * duration)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            t = i / n
            freq = freq_start + (freq_end - freq_start) * (t ** 0.7)
            env = math.sin(math.pi * t) ** 0.65
            sample = math.sin(2.0 * math.pi * freq * (i / sr)) * env * volume
            frames += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
        wf.writeframes(bytes(frames))


def get_audio_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return max(0.3, float(out))


def download_bgm_from_url(url: str, cache_dir: Path) -> Path:
    """Download background audio from a YouTube/audio URL via yt-dlp into cache_dir."""
    if not shutil.which("yt-dlp"):
        raise RuntimeError(
            "yt-dlp is required to download BGM from a link. Install with: python3 -m pip install yt-dlp"
        )
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
    mp3_path = cache_dir / f"bgm_{digest}.mp3"
    credit_path = cache_dir / f"bgm_{digest}.txt"

    if mp3_path.exists() and mp3_path.stat().st_size > 0:
        if credit_path.exists():
            print(f"[BGM cache] {credit_path.read_text(encoding='utf-8').strip()}")
        return mp3_path

    # Grab track title & uploader for automatic YouTube description credit
    credit_line = f"BGM: {url}"
    try:
        meta = subprocess.check_output(
            ["yt-dlp", "--no-playlist", "--print", "%(title)s — %(uploader)s", url],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if meta:
            credit_line = f"BGM: {meta} ({url})"
    except Exception:
        pass

    out_template = str(cache_dir / f"bgm_{digest}.%(ext)s")
    subprocess.check_call(
        [
            "yt-dlp",
            "--no-playlist",
            "-x",
            "--audio-format",
            "mp3",
            "--audio-quality",
            "0",
            "-o",
            out_template,
            url,
        ]
    )
    if not mp3_path.exists():
        raise FileNotFoundError(f"Expected downloaded BGM file not found at {mp3_path}")

    credit_path.write_text(credit_line + "\n", encoding="utf-8")
    print(f"[BGM downloaded] {credit_line}")
    return mp3_path


async def synth_tts(text: str, voice: str, out_path: Path, rate: str = "+0%") -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


def estimate_read_duration(text: str, min_sec: float = 1.6, wps: float = 3.2) -> float:
    words = max(1, len(text.split()))
    return round(max(min_sec, min(6.5, 0.8 + words / wps)), 2)


def build_html(story: dict, width: int, height: int, aspect: str) -> str:
    theme = story.get("theme", {})
    accent = theme.get("accent", "#60A5FA")
    bg_top = theme.get("bg_top", "#090B1A")
    bg_bottom = theme.get("bg_bottom", "#1B1538")
    chat_title = html.escape(story.get("chat_title", "Anime Squad"))
    chat_subtitle = html.escape(story.get("chat_subtitle", "4 members · online"))
    episode_label = html.escape(story.get("episode_label", ""))

    is_vertical = aspect == "9:16"
    card_w = "92%" if is_vertical else "68%"
    card_h = "86%" if is_vertical else "90%"
    font_size = "32px" if is_vertical else "27px"
    title_size = "38px" if is_vertical else "32px"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    font-family: "Inter", "Roboto", "DejaVu Sans", system-ui, sans-serif;
    color: #F8FAFC;
    background: radial-gradient(circle at 20% 20%, #2B1E5C 0%, transparent 45%),
                radial-gradient(circle at 82% 78%, #16325C 0%, transparent 48%),
                linear-gradient(155deg, {bg_top} 0%, {bg_bottom} 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }}
  .stars {{
    position: absolute;
    inset: 0;
    background-image:
      radial-gradient(2px 2px at 10% 18%, rgba(255,255,255,0.75), transparent),
      radial-gradient(1.5px 1.5px at 26% 72%, rgba(186,230,253,0.7), transparent),
      radial-gradient(2.5px 2.5px at 78% 15%, rgba(255,255,255,0.65), transparent),
      radial-gradient(1.5px 1.5px at 88% 44%, rgba(244,114,182,0.55), transparent),
      radial-gradient(2px 2px at 64% 88%, rgba(255,255,255,0.6), transparent),
      radial-gradient(1.5px 1.5px at 42% 10%, rgba(196,181,253,0.65), transparent),
      radial-gradient(2px 2px at 14% 90%, rgba(255,255,255,0.5), transparent),
      radial-gradient(1.5px 1.5px at 93% 84%, rgba(147,197,253,0.6), transparent);
    pointer-events: none;
  }}
  .episode-pill {{
    position: absolute;
    top: 28px;
    left: 36px;
    padding: 8px 18px;
    border-radius: 999px;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #E2E8F0;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.25);
  }}
  .phone {{
    position: relative;
    width: {card_w};
    height: {card_h};
    background: rgba(10, 14, 28, 0.88);
    border: 1.5px solid rgba(148, 163, 184, 0.22);
    border-radius: 36px;
    box-shadow: 0 32px 90px rgba(0, 0, 0, 0.65), 0 0 60px rgba(96, 165, 250, 0.12);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
  .header {{
    padding: 26px 34px;
    background: rgba(17, 24, 39, 0.92);
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .header-left {{
    display: flex;
    align-items: center;
    gap: 18px;
  }}
  .group-badge {{
    width: 60px;
    height: 60px;
    border-radius: 50%;
    background: linear-gradient(135deg, {accent}, #A855F7);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 28px;
    font-weight: 800;
    color: #0F172A;
    box-shadow: 0 0 22px rgba(96, 165, 250, 0.35);
  }}
  .chat-title {{
    font-size: {title_size};
    font-weight: 800;
    color: #F8FAFC;
    line-height: 1.1;
  }}
  .chat-sub {{
    font-size: 20px;
    color: #94A3B8;
    margin-top: 4px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .dot-online {{
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: #22C55E;
    box-shadow: 0 0 8px #22C55E;
    display: inline-block;
  }}
  .header-clock {{
    font-size: 22px;
    font-weight: 600;
    color: #CBD5E1;
  }}
  .messages {{
    flex: 1;
    padding: 30px 36px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    gap: 18px;
    overflow: hidden;
  }}
  .timestamp {{
    align-self: center;
    padding: 6px 16px;
    border-radius: 999px;
    font-size: 18px;
    font-weight: 600;
    color: #CBD5E1;
    background: rgba(30, 41, 59, 0.85);
    margin: 6px 0;
  }}
  .narrator {{
    align-self: center;
    max-width: 86%;
    text-align: center;
    font-size: {font_size};
    font-style: italic;
    line-height: 1.38;
    color: #E2E8F0;
    background: rgba(51, 65, 85, 0.42);
    border-left: 4px solid {accent};
    border-radius: 14px;
    padding: 14px 24px;
  }}
  .row {{
    display: flex;
    align-items: flex-end;
    gap: 14px;
    width: 100%;
    transition: opacity 0.1s linear, transform 0.1s linear;
  }}
  .row.right {{
    justify-content: flex-end;
  }}
  .avatar {{
    width: 56px;
    height: 56px;
    border-radius: 50%;
    flex-shrink: 0;
    object-fit: cover;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    font-weight: 800;
    color: #0F172A;
    border: 2px solid rgba(255,255,255,0.22);
  }}
  .bubble-wrap {{
    display: flex;
    flex-direction: column;
    max-width: 74%;
  }}
  .row.right .bubble-wrap {{
    align-items: flex-end;
  }}
  .sender-name {{
    font-size: 19px;
    font-weight: 700;
    margin: 0 0 5px 10px;
    color: #CBD5E1;
  }}
  .bubble {{
    font-size: {font_size};
    line-height: 1.35;
    padding: 16px 24px;
    border-radius: 26px;
    word-wrap: break-word;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
  }}
  .row.left .bubble {{
    background: #1E293B;
    color: #F8FAFC;
    border-bottom-left-radius: 8px;
  }}
  .row.right .bubble {{
    background: linear-gradient(135deg, #2563EB, {accent});
    color: #FFFFFF;
    border-bottom-right-radius: 8px;
  }}
  .meta {{
    font-size: 17px;
    color: #94A3B8;
    margin: 5px 10px 0 10px;
  }}
  .typing-dots {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 6px 4px;
  }}
  .typing-dots span {{
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: #CBD5E1;
    display: inline-block;
  }}
  .typing-dots span:nth-child(2) {{ opacity: 0.65; }}
  .typing-dots span:nth-child(3) {{ opacity: 0.35; }}
</style>
</head>
<body>
  <div class="stars"></div>
  {"<div class='episode-pill'>" + episode_label + "</div>" if episode_label else ""}
  <div class="phone">
    <div class="header">
      <div class="header-left">
        <div class="group-badge">{chat_title[:1].upper()}</div>
        <div>
          <div class="chat-title">{chat_title}</div>
          <div class="chat-sub"><span class="dot-online"></span>{chat_subtitle}</div>
        </div>
      </div>
      <div class="header-clock" id="clock">{html.escape(story.get("start_time", "11:42 PM"))}</div>
    </div>
    <div class="messages" id="messages"></div>
  </div>
  <script>
    window.renderState = function(items, clockText, slideOffset, opacityVal) {{
      if (clockText) document.getElementById('clock').textContent = clockText;
      const box = document.getElementById('messages');
      box.innerHTML = '';
      items.forEach((it, idx) => {{
        const isLast = idx === items.length - 1;
        if (it.type === 'timestamp') {{
          const el = document.createElement('div');
          el.className = 'timestamp';
          el.textContent = it.text;
          box.appendChild(el);
          return;
        }}
        if (it.type === 'narrator') {{
          const el = document.createElement('div');
          el.className = 'narrator';
          el.textContent = it.text;
          if (isLast && slideOffset !== undefined) {{
            el.style.transform = `translateY(${{slideOffset}}px)`;
            el.style.opacity = opacityVal;
          }}
          box.appendChild(el);
          return;
        }}
        const side = it.side || 'left';
        const row = document.createElement('div');
        row.className = 'row ' + side;
        if (isLast && slideOffset !== undefined) {{
          row.style.transform = `translateY(${{slideOffset}}px)`;
          row.style.opacity = opacityVal;
        }}
        const appendAvatar = () => {{
          if (it.avatar_uri) {{
            const img = document.createElement('img');
            img.className = 'avatar';
            img.src = it.avatar_uri;
            row.appendChild(img);
          }} else if (side === 'left') {{
            const av = document.createElement('div');
            av.className = 'avatar';
            av.style.background = it.color || '#93C5FD';
            av.textContent = (it.sender_name || '?')[0].toUpperCase();
            row.appendChild(av);
          }}
        }};
        if (side === 'left') appendAvatar();
        const wrap = document.createElement('div');
        wrap.className = 'bubble-wrap';
        if (it.sender_name && (side === 'left' || it.avatar_uri)) {{
          const nm = document.createElement('div');
          nm.className = 'sender-name';
          nm.style.color = it.color || '#CBD5E1';
          if (side === 'right') nm.style.margin = '0 10px 5px 0';
          nm.textContent = it.sender_name;
          wrap.appendChild(nm);
        }}
        const bubble = document.createElement('div');
        bubble.className = 'bubble';
        if (it.typing) {{
          bubble.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
        }} else {{
          bubble.textContent = it.text;
        }}
        wrap.appendChild(bubble);
        if (!it.typing && it.meta) {{
          const meta = document.createElement('div');
          meta.className = 'meta';
          meta.textContent = it.meta;
          wrap.appendChild(meta);
        }}
        row.appendChild(wrap);
        if (side === 'right') appendAvatar();
        box.appendChild(row);
      }});
    }};
  </script>
</body>
</html>
"""


def build_audio_track(
    events: list[tuple[float, Path]],
    total_dur: float,
    out_wav: Path,
    bgm_path: Path | None = None,
    bgm_volume: float = 0.14,
) -> None:
    """Mix all SFX/TTS events onto a master timeline, optionally adding ducked BGM."""
    if not events and not bgm_path:
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-t",
                f"{total_dur:.3f}",
                str(out_wav),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    filter_parts = []
    mix_labels = ["[0:a]"]
    input_idx = 1

    for start_sec, wav_file in events:
        cmd += ["-i", str(wav_file)]
        delay_ms = max(0, int(start_sec * 1000))
        lbl = f"a{input_idx}"
        filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},aresample=44100[{lbl}]")
        mix_labels.append(f"[{lbl}]")
        input_idx += 1

    n_mix = len(mix_labels)
    filter_parts.append(f"{''.join(mix_labels)}amix=inputs={n_mix}:normalize=0:dropout_transition=0[voice_sfx]")

    if bgm_path and bgm_path.exists():
        cmd += ["-stream_loop", "-1", "-i", str(bgm_path)]
        filter_parts.append(f"[{input_idx}:a]atrim=0:{total_dur:.3f},volume={bgm_volume:.3f},aresample=44100[bgm]")
        filter_parts.append("[voice_sfx][bgm]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.0:LRA=11[outa]")
    else:
        filter_parts.append("[voice_sfx]loudnorm=I=-14:TP=-1.0:LRA=11[outa]")

    cmd += [
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[outa]",
        "-t",
        f"{total_dur:.3f}",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(out_wav),
    ]
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def render_story(
    story_path: Path,
    out_mp4: Path,
    aspect: str = "16:9",
    use_tts: bool = False,
    bgm_path: Path | None = None,
    bgm_volume: float = 0.14,
    max_visible: int = 8,
) -> None:
    from playwright.async_api import async_playwright

    story = json.loads(story_path.read_text(encoding="utf-8"))
    characters = story.get("characters", {})
    messages = story.get("messages", [])
    base_dir = story_path.parent

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)

    work = Path(tempfile.mkdtemp(prefix="chattales_anime_"))
    try:
        pop_in = work / "pop_in.wav"
        pop_out = work / "pop_out.wav"
        make_pop_wav(pop_in, freq_start=440.0, freq_end=680.0, duration=0.08, volume=0.15)
        make_pop_wav(pop_out, freq_start=620.0, freq_end=920.0, duration=0.075, volume=0.13)

        html_file = work / "scene.html"
        html_file.write_text(build_html(story, width, height, aspect), encoding="utf-8")

        frames: list[tuple[Path, float]] = []
        audio_events: list[tuple[float, Path]] = []
        history: list[dict] = []
        current_clock = story.get("start_time", "11:42 PM")
        t = 0.0
        frame_idx = 0

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(viewport={"width": width, "height": height})
            await page.goto(html_file.as_uri())

            async def snap(items: list[dict], dur: float, slide_offset: float = 0, opacity: float = 1.0) -> None:
                nonlocal frame_idx, t
                fp = work / f"frame_{frame_idx:05d}.png"
                await page.evaluate(
                    "([items, clk, off, op]) => window.renderState(items, clk, off, op)",
                    [items[-max_visible:], current_clock, slide_offset, opacity],
                )
                await page.screenshot(path=str(fp))
                frames.append((fp, dur))
                frame_idx += 1
                t += dur

            # Brief opening frame
            await snap(history, 0.7)

            for i, msg in enumerate(messages):
                mtype = msg.get("type", "message")
                if "clock" in msg:
                    current_clock = msg["clock"]

                if mtype == "timestamp":
                    history.append({"type": "timestamp", "text": msg["text"]})
                    await snap(history, float(msg.get("duration", 1.1)))
                    continue

                if mtype == "narrator":
                    text = msg["text"]
                    dur = float(msg.get("duration", estimate_read_duration(text, min_sec=2.0)))
                    if use_tts and story.get("narrator_voice"):
                        mp3 = work / f"tts_{i:04d}.mp3"
                        await synth_tts(text, story["narrator_voice"], mp3)
                        dur = max(dur, get_audio_duration(mp3) + 0.35)
                        audio_events.append((t + 0.05, mp3))
                    history.append({"type": "narrator", "text": text})
                    await snap(history, 0.06, slide_offset=18, opacity=0.45)
                    await snap(history, 0.06, slide_offset=8, opacity=0.8)
                    await snap(history, max(0.4, dur - 0.12))
                    continue

                cid = msg.get("character", "")
                char = characters.get(cid, {})
                color = char.get("color", "#93C5FD")
                name = char.get("name", cid or "Unknown")
                reader_keys = {"yn", "y/n", "y-n", "y_n", "you", "reader", "me"}
                is_reader = bool(char.get("is_reader")) or cid.strip().lower() in reader_keys or name.strip().lower() in reader_keys
                side = "right" if is_reader else "left"
                avatar_uri = None
                if char.get("avatar"):
                    av_path = (base_dir / char["avatar"]).resolve()
                    if av_path.exists():
                        avatar_uri = av_path.as_uri()

                typing_sec = float(msg.get("typing", 0.9 if side == "left" else 0.0))
                if typing_sec > 0 and side == "left":
                    typing_item = {
                        "type": "message",
                        "side": side,
                        "sender_name": name,
                        "color": color,
                        "avatar_uri": avatar_uri,
                        "typing": True,
                    }
                    await snap(history + [typing_item], typing_sec)

                text = msg["text"]
                item = {
                    "type": "message",
                    "side": side,
                    "sender_name": name,
                    "color": color,
                    "avatar_uri": avatar_uri,
                    "text": text,
                    "meta": msg.get("meta", ""),
                }
                history.append(item)

                audio_events.append((t + 0.01, pop_in if side == "left" else pop_out))
                hold = float(msg.get("duration", estimate_read_duration(text)))
                if use_tts and char.get("voice"):
                    mp3 = work / f"tts_{i:04d}.mp3"
                    await synth_tts(text, char["voice"], mp3, rate=char.get("rate", "+0%"))
                    hold = max(hold, get_audio_duration(mp3) + 0.35)
                    audio_events.append((t + 0.08, mp3))

                # Crisp 3-step slide-up animation
                await snap(history, 0.05, slide_offset=22, opacity=0.45)
                await snap(history, 0.05, slide_offset=9, opacity=0.82)
                await snap(history, max(0.35, hold - 0.10))

            # Clean outro hold
            await snap(history, 1.5)
            await browser.close()

        # Build FFmpeg concat list
        concat_txt = work / "concat.txt"
        lines = []
        for fp, dur in frames:
            lines.append(f"file '{fp}'")
            lines.append(f"duration {dur:.4f}")
        lines.append(f"file '{frames[-1][0]}'")
        concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

        audio_wav = work / "master_audio.wav"
        build_audio_track(audio_events, t, audio_wav, bgm_path=bgm_path, bgm_volume=bgm_volume)

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-i",
                str(audio_wav),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-r",
                "30",
                "-crf",
                "19",
                "-preset",
                "medium",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(out_mp4),
            ]
        )
        print(f"Rendered {out_mp4} ({t:.1f}s, {len(messages)} story beats, {aspect})")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render PG-13 anime texting stories to MP4.")
    parser.add_argument("story", type=Path, help="Path to story JSON file")
    parser.add_argument("-o", "--output", type=Path, default=Path("out.mp4"), help="Output MP4 path")
    parser.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9", help="Output aspect ratio")
    parser.add_argument("--tts", action="store_true", help="Enable per-character edge-tts voiceovers")
    parser.add_argument(
        "--bgm",
        type=str,
        default=None,
        help="Optional local BGM audio file path OR YouTube/audio URL (auto-downloaded via yt-dlp)",
    )
    parser.add_argument(
        "--bgm-url",
        type=str,
        default=None,
        help="Alias for passing a YouTube/audio URL (auto-downloaded via yt-dlp into bgm/)",
    )
    parser.add_argument("--bgm-volume", type=float, default=0.14, help="BGM mix volume (default: 0.14)")
    parser.add_argument("--bgm-cache", type=Path, default=Path("bgm"), help="Cache folder for downloaded BGM")
    parser.add_argument("--max-visible", type=int, default=8, help="Max bubbles visible on screen at once")
    args = parser.parse_args()

    bgm_input = args.bgm_url or args.bgm
    resolved_bgm: Path | None = None
    if bgm_input:
        if bgm_input.startswith(("http://", "https://")):
            resolved_bgm = download_bgm_from_url(bgm_input, args.bgm_cache)
        else:
            resolved_bgm = Path(bgm_input)

    asyncio.run(
        render_story(
            args.story,
            args.output,
            aspect=args.aspect,
            use_tts=args.tts,
            bgm_path=resolved_bgm,
            bgm_volume=args.bgm_volume,
            max_visible=args.max_visible,
        )
    )


if __name__ == "__main__":
    main()
