#!/usr/bin/env python3
"""Build Play listing art from existing game sprites (Pillow)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / "assets" / "sprites"
STORE = ROOT / "assets" / "store"
ICON = ROOT / "assets" / "icon.png"


def _cover(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    tw, th = size
    scale = max(tw / im.width, th / im.height)
    resized = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.Resampling.LANCZOS)
    left = (resized.width - tw) // 2
    top = (resized.height - th) // 2
    return resized.crop((left, top, left + tw, top + th))


def _paste_fit(dst: Image.Image, src: Image.Image, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    fitted = src.convert("RGBA")
    fitted.thumbnail((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    px = x0 + (x1 - x0 - fitted.width) // 2
    py = y0 + (y1 - y0 - fitted.height) // 2
    dst.alpha_composite(fitted, (px, py))


def write_icon() -> None:
    src = Image.open(ICON).convert("RGBA")
    if src.size != (512, 512):
        src = src.resize((512, 512), Image.Resampling.LANCZOS)
    src.save(ICON, format="PNG")
    STORE.mkdir(parents=True, exist_ok=True)
    src.save(STORE / "icon-512.png", format="PNG")


def write_feature() -> None:
    splash = Image.open(SPRITES / "splash_booth.png").convert("RGB")
    # Title + monkey sit in the upper half of the 1024x1536 splash.
    cropped = splash.crop((0, 80, splash.width, 80 + int(splash.width * 500 / 1024)))
    feature = cropped.resize((1024, 500), Image.Resampling.LANCZOS)
    STORE.mkdir(parents=True, exist_ok=True)
    feature.save(STORE / "feature-graphic.png", format="PNG")


def write_screenshots() -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    splash = Image.open(SPRITES / "splash_booth.png").convert("RGB")
    shot1 = _cover(splash, (1080, 1920))
    shot1.save(STORE / "screenshot-01-title.png", format="PNG")

    bg = Image.open(SPRITES / "bg_booth.png").convert("RGBA")
    play = _cover(bg, (1080, 1920)).convert("RGBA")
    dobby = Image.open(SPRITES / "player_dobby.png").convert("RGBA")
    _paste_fit(play, dobby, (360, 1320, 720, 1800))
    teen = Image.open(SPRITES / "enemy_teen.png").convert("RGBA")
    _paste_fit(play, teen, (120, 280, 420, 680))
    box = Image.open(SPRITES / "enemy_box.png").convert("RGBA")
    _paste_fit(play, box, (680, 220, 980, 560))
    draw = ImageDraw.Draw(play)
    try:
        font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "PressStart2P.ttf"), 28)
    except OSError:
        font = ImageFont.load_default()
    draw.text((48, 64), "BOOTH BLASTER", fill=(255, 105, 180), font=font)
    draw.text((48, 120), "Laser Monkey vs the Con Crowd", fill=(245, 235, 210), font=font)
    play.convert("RGB").save(STORE / "screenshot-02-play.png", format="PNG")


def main() -> None:
    write_icon()
    write_feature()
    write_screenshots()
    print("Wrote", STORE)


if __name__ == "__main__":
    main()
