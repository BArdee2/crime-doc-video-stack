#!/usr/bin/env python3
"""
make_thumbnail.py — Free automated Canva + remove.bg replacement for anime texting-story thumbnails.
Zero AI image generation: takes your supplied character images, removes backgrounds
automatically via rembg (optional; transparent PNGs also work directly), lines up
3–4 character cutouts across a dark starry cosmic backdrop, and adds a clean bold
white top headline + optional preview chat bubble sticker.

Dependencies:
  python3 -m pip install pillow
  python3 -m pip install rembg onnxruntime   # optional, for automatic background removal

Usage:
  python3 make_thumbnail.py \
    --title "When You Text the Wrong Group Chat Before the Festival" \
    --tag "GROUP CHAT · EP. 1" \
    --chars avatars/char1.png avatars/char2.png avatars/char3.png \
    --bubble "Wait don't delete it, I screenshotted it." \
    --palette purple \
    -o thumbnail.png
"""

from __future__ import annotations

import argparse
import math
import random
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PALETTES = {
    "purple": ((17, 10, 40), (76, 29, 118), (192, 132, 252)),
    "navy": ((8, 16, 42), (24, 58, 128), (96, 165, 250)),
    "crimson": ((32, 6, 16), (118, 18, 38), (251, 113, 133)),
    "rose": ((38, 10, 32), (132, 28, 88), (244, 114, 182)),
    "slate": ((11, 18, 32), (38, 56, 86), (148, 163, 184)),
}

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf",
    "/usr/share/fonts/truetype/montserrat/Montserrat-Bold.ttf",
    "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def remove_bg_if_needed(img_path: Path, use_rembg: bool) -> Image.Image:
    im = Image.open(img_path).convert("RGBA")
    if not use_rembg:
        return im
    # Skip rembg if image already has substantial transparency
    alpha = im.getchannel("A")
    extrema = alpha.getextrema()
    if extrema[0] < 20:
        return im
    try:
        from rembg import remove  # type: ignore

        return remove(im).convert("RGBA")
    except Exception as exc:
        print(f"[warn] rembg skipped for {img_path.name} ({exc}); using image as-is")
        return im


def trim_transparent(im: Image.Image) -> Image.Image:
    bbox = im.getbbox()
    return im.crop(bbox) if bbox else im


def make_cosmic_bg(w: int, h: int, palette_name: str, seed: int = 42) -> Image.Image:
    c1, c2, glow = PALETTES.get(palette_name, PALETTES["purple"])
    bg = Image.new("RGB", (w, h), c1)
    draw = ImageDraw.Draw(bg)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * (t ** 1.2))
        g = int(c1[1] + (c2[1] - c1[1]) * (t ** 1.2))
        b = int(c1[2] + (c2[2] - c1[2]) * (t ** 1.2))
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Soft nebula glow
    neb = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    nd = ImageDraw.Draw(neb)
    nd.ellipse((int(w * 0.1), int(h * 0.2), int(w * 0.9), int(h * 1.1)), fill=(*glow, 55))
    neb = neb.filter(ImageFilter.GaussianBlur(radius=95))
    bg = Image.alpha_composite(bg.convert("RGBA"), neb)

    # Stars & subtle sparkle crosses
    rng = random.Random(seed)
    sd = ImageDraw.Draw(bg)
    for _ in range(130):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        rad = rng.choice([1, 1, 1, 2, 2, 3])
        alpha = rng.randint(110, 245)
        col = (255, 255, 255, alpha)
        sd.ellipse((x - rad, y - rad, x + rad, y + rad), fill=col)
        if rad == 3 and rng.random() < 0.45:
            sd.line([(x - 8, y), (x + 8, y)], fill=(255, 255, 255, 190), width=1)
            sd.line([(x, y - 8), (x, y + 8)], fill=(255, 255, 255, 190), width=1)

    return bg


def place_characters(canvas: Image.Image, char_paths: list[Path], use_rembg: bool, top_margin: int) -> None:
    if not char_paths:
        return
    w, h = canvas.size
    count = len(char_paths)
    slot_w = int(w / max(1, count))
    target_h = int(h - top_margin + 28)

    for idx, p in enumerate(char_paths):
        im = trim_transparent(remove_bg_if_needed(p, use_rembg))
        scale = min((slot_w * 1.18) / max(1, im.width), target_h / max(1, im.height))
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)

        cx = int(slot_w * (idx + 0.5))
        x = cx - nw // 2
        y = h - nh + 18

        # Subtle dark drop shadow behind cutout for pop
        shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        shadow.paste((0, 0, 0, 145), mask=im.getchannel("A"))
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius=14))
        canvas.alpha_composite(shadow, (max(-nw, x), max(0, y + 6)))
        canvas.alpha_composite(im, (x, y))


def draw_chat_bubble(canvas: Image.Image, text: str) -> None:
    if not text.strip():
        return
    w, h = canvas.size
    font = load_font(26)
    lines = textwrap.wrap(text.strip(), width=28)[:3]
    draw = ImageDraw.Draw(canvas)
    pad_x, pad_y = 22, 16
    line_h = 34
    max_tw = max((draw.textbbox((0, 0), ln, font=font)[2] for ln in lines), default=120)
    bw = max_tw + pad_x * 2
    bh = len(lines) * line_h + pad_y * 2 - 4
    # Keep bottom-right clear for YouTube duration badge
    bx = w - bw - 40
    by = h - bh - 92
    draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=24, fill=(15, 23, 42, 235), outline=(255, 255, 255, 110), width=2)
    ty = by + pad_y
    for ln in lines:
        draw.text((bx + pad_x, ty), ln, font=font, fill=(248, 250, 252, 255))
        ty += line_h


def draw_top_headline(canvas: Image.Image, title: str, tag: str, accent: tuple[int, int, int]) -> int:
    w, _ = canvas.size
    # Soft top dark fade so white headline always reads crisply
    fade = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for y in range(260):
        a = int(185 * (1 - y / 260) ** 1.4)
        fd.line([(0, y), (w, y)], fill=(5, 5, 15, a))
    canvas.alpha_composite(fade)

    draw = ImageDraw.Draw(canvas)
    title_font = load_font(56)
    lines = textwrap.wrap(title.strip(), width=34)[:3]
    y = 32
    line_h = 66
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=title_font)
        tw = bbox[2] - bbox[0]
        x = (w - tw) // 2
        draw.text((x, y), ln, font=title_font, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 230))
        y += line_h

    if tag.strip():
        tag_font = load_font(24)
        tb = draw.textbbox((0, 0), tag.strip(), font=tag_font)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        px, py = 20, 8
        rx = (w - (tw + px * 2)) // 2
        ry = y + 8
        draw.rounded_rectangle((rx, ry, rx + tw + px * 2, ry + th + py * 2 + 4), radius=999, fill=(*accent, 235))
        draw.text((rx + px, ry + py - 1), tag.strip(), font=tag_font, fill=(10, 10, 22, 255))
        y = ry + th + py * 2 + 16
    return y + 10


def main() -> None:
    parser = argparse.ArgumentParser(description="Build cosmic anime texting-story thumbnails (no AI image gen).")
    parser.add_argument("--title", required=True, help="Top white hook headline")
    parser.add_argument("--tag", default="", help="Optional small pill badge (e.g. 'GROUP CHAT · EP. 1')")
    parser.add_argument("--chars", nargs="*", type=Path, default=[], help="1–4 character image paths")
    parser.add_argument("--bubble", default="", help="Optional preview dark-mode chat bubble text")
    parser.add_argument("--palette", choices=list(PALETTES.keys()), default="purple")
    parser.add_argument("--no-rembg", action="store_true", help="Skip rembg background removal")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("-o", "--output", type=Path, default=Path("thumbnail.png"))
    args = parser.parse_args()

    w, h = 1280, 720
    canvas = make_cosmic_bg(w, h, args.palette, seed=args.seed)
    top_y = max(210, draw_top_headline(canvas, args.title, args.tag, PALETTES[args.palette][2]))
    place_characters(canvas, args.chars[:4], use_rembg=not args.no_rembg, top_margin=top_y)
    # Re-draw headline slightly crisp on top of very tall cutouts
    draw_top_headline(canvas, args.title, args.tag, PALETTES[args.palette][2])
    draw_chat_bubble(canvas, args.bubble)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(args.output, format="PNG", optimize=True)
    print(f"Saved thumbnail -> {args.output} ({w}x{h}, {len(args.chars[:4])} character(s))")


if __name__ == "__main__":
    main()
