#!/usr/bin/env python3
"""从 assets/img/character.png 生成官网使用的形象资源。

- 人物原图本身就是官网形象，裁成头像 / 半身 / 全身三种构图；
- 所有 PNG 产物都写入 `QSICK-Watermark` 字节级水印（见 server/watermark.py），
  不影响显示，但文件字节里能搜到官网地址；
- 同时重绘 og.png 社交分享图。

依赖 Pillow。字体优先使用 .fonts-src/ 下的变量字体（构建机本地），
找不到时退回 Windows 系统字体；再找不到就用 Pillow 默认字体。
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from watermark import VALUE, watermark_png  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "img"
SRC = IMG / "character.png"
FONT_DIR = ROOT / ".fonts-src"

# 构图：人物原图 694x1496，白底
SQUARE_BOX = (80, 10, 614, 544)      # 头 + 手 + 肩，方形头像
FACE_BOX = (190, 90, 480, 380)       # 收紧到脸，用于小图标
BUST_BOX = (60, 0, 644, 700)         # 半身，用于首屏人物卡
BUST_SIZE = (300, 360)               # 首屏 2x 显示足够，控制体积
STAND_SIZE = (280, 604)              # 全身，用于社区立牌


def font(path: Path, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(str(path), size)
        if weight is not None:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
        return f
    except Exception:
        return ImageFont.load_default()


def pick_fonts():
    candidates_display = [FONT_DIR / "Outfit-var.ttf", Path(r"C:\Windows\Fonts\seguisb.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")]
    candidates_cjk = [FONT_DIR / "NotoSansSC-var.ttf", Path(r"C:\Windows\Fonts\msyhbd.ttc"), Path(r"C:\Windows\Fonts\msyh.ttc")]
    candidates_mono = [FONT_DIR / "JetBrainsMono-var.ttf", Path(r"C:\Windows\Fonts\consola.ttf")]
    def first(paths):
        for p in paths:
            if p.is_file():
                return p
        return paths[0]
    return first(candidates_display), first(candidates_cjk), first(candidates_mono)


def save_png(image: Image.Image, name: str, **kwargs) -> None:
    path = IMG / name
    image.save(path, "PNG", optimize=True, **kwargs)
    status = watermark_png(path)
    print(f"{status:7} {name:24} {path.stat().st_size / 1024:7.1f} KiB")


def generate_assets() -> None:
    src = Image.open(SRC).convert("RGBA")
    watermark_png(SRC)

    square = src.crop(SQUARE_BOX)
    face = src.crop(FACE_BOX)
    bust = src.crop(BUST_BOX)
    stand = src.resize(STAND_SIZE, Image.LANCZOS)

    save_png(square.resize((512, 512), Image.LANCZOS), "avatar-512.png")
    save_png(square.resize((192, 192), Image.LANCZOS), "avatar-192.png")
    save_png(face.resize((64, 64), Image.LANCZOS), "avatar-64.png")
    save_png(face.resize((180, 180), Image.LANCZOS), "apple-touch-icon.png")
    save_png(face.resize((32, 32), Image.LANCZOS), "favicon-32.png")
    save_png(face.resize((64, 64), Image.LANCZOS), "favicon-64.png")
    save_png(bust.resize(BUST_SIZE, Image.LANCZOS), "character-bust.png")
    save_png(stand, "character-stand.png")

    # ICO：多尺寸
    ico = face.resize((64, 64), Image.LANCZOS)
    ico.save(ROOT / "favicon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)])
    print(f"generated favicon.ico")


def rounded_card(image: Image.Image, radius: int = 58) -> Image.Image:
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, image.size[0] - 1, image.size[1] - 1], radius=radius, fill=255)
    card = Image.new("RGBA", image.size, (255, 255, 255, 255))
    card.paste(image, (0, 0), mask)
    return card


def generate_og() -> None:
    display_path, cjk_path, mono_path = pick_fonts()
    W, H = 1200, 630

    # 背景：浅蓝白 + 蓝/黄光斑 + 网格
    bg = Image.new("RGB", (W, H), "#f7faff")
    draw = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=(int(247 - 9 * t), int(250 - 6 * t), 255))

    blobs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    bd.ellipse([-200, -260, 520, 380], fill=(47, 107, 255, 95))
    bd.ellipse([850, -180, 1450, 330], fill=(255, 207, 77, 120))
    bd.ellipse([280, 420, 940, 940], fill=(122, 164, 255, 55))
    blobs = blobs.filter(ImageFilter.GaussianBlur(110))
    base = Image.alpha_composite(bg.convert("RGBA"), blobs)

    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 76):
        gd.line([(x, 0), (x, H)], fill=(29, 78, 216, 12), width=1)
    for y in range(0, H, 76):
        gd.line([(0, y), (W, y)], fill=(29, 78, 216, 12), width=1)
    base = Image.alpha_composite(base, grid)

    # 左侧人物卡
    char = Image.open(SRC).convert("RGB").crop(SQUARE_BOX).resize((330, 330), Image.LANCZOS)
    char = rounded_card(char, 56)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([74, 176, 444, 546], radius=64, fill=(17, 45, 105, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    base = Image.alpha_composite(base, shadow)
    base.alpha_composite(char, (94, 160))

    # 右侧文字
    d = ImageDraw.Draw(base)
    title_font = font(display_path, 168, 800)
    title = "QSICK"
    d.text((470, 130), title, font=title_font, fill=(29, 78, 216))
    tw = d.textlength(title, font=title_font)
    d.ellipse([470 + tw + 26, 250, 470 + tw + 52, 276], fill=(255, 207, 77))

    d.text((474, 318), "QQNT  ·  API  BRIDGE", font=font(mono_path, 19, 500), fill=(4, 90, 190))
    d.text((470, 354), "把 QQNT 的能力，导出成协议。", font=font(cjk_path, 44, 800), fill=(10, 26, 56))
    d.text((474, 428), "OneBot v11+ / Milky · 插件系统 · 可视化 WebUI", font=font(cjk_path, 20, 400), fill=(86, 106, 144))

    chips = ["OneBot v11+", "Milky · in dev", "character.png", "www.sickcc.online/QSICK"]
    cx, cy = 474, 480
    for i, label in enumerate(chips):
        chip_font = font(mono_path, 15, 500)
        w = d.textlength(label, font=chip_font)
        fg = (29, 78, 216) if i % 2 == 0 else (154, 106, 0)
        fill = (232, 240, 255) if i % 2 == 0 else (255, 246, 218)
        d.rounded_rectangle([cx, cy, cx + w + 26, cy + 34], radius=9, fill=fill, outline=(255, 255, 255), width=1)
        d.text((cx + 13, cy + 8), label, font=chip_font, fill=fg)
        cx += int(w) + 35

    d.line([(94, 566), (1106, 566)], fill=(29, 78, 216, 60), width=1)
    d.text((94, 582), "QSICK 形象 · character.png（含隐藏水印）", font=font(cjk_path, 18, 500), fill=(86, 106, 144))

    path = IMG / "og.png"
    base.convert("RGB").save(path, "PNG", optimize=True)
    status = watermark_png(path)
    print(f"{status:7} og.png                   {path.stat().st_size / 1024:7.1f} KiB")


def main() -> int:
    if not SRC.is_file():
        print(f"missing source: {SRC}", file=sys.stderr)
        return 1
    print("watermark value:", VALUE.decode())
    generate_assets()
    generate_og()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
