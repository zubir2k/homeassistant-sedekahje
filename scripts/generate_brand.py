"""Generate Home Assistant brand PNG assets from official sedekah.je/masjid.svg."""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import resvg_py

ROOT = Path(__file__).resolve().parent.parent
SVG_PATH = ROOT / "assets" / "brand" / "masjid.svg"
BRAND_DIR = ROOT / "custom_components" / "sedekahje" / "brand"

DARK_TEXT = (15, 23, 42, 255)
LIGHT_TEXT = (248, 250, 252, 255)


def _render_masjid_icon(size: int, padding_ratio: float = 0.06) -> Image.Image:
    """Render official masjid.svg centered on a transparent square canvas."""
    svg_text = SVG_PATH.read_text(encoding="utf-8")
    inner_size = int(size * (1 - 2 * padding_ratio))
    png_bytes = resvg_py.svg_to_bytes(
        svg_string=svg_text,
        width=inner_size,
        height=inner_size,
    )
    rendered = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    offset = ((size - rendered.width) // 2, (size - rendered.height) // 2)
    canvas.paste(rendered, offset, rendered)
    return canvas


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _draw_gradient_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    top_color: tuple[int, int, int],
    bottom_color: tuple[int, int, int],
) -> None:
    """Draw vertically gradient-filled text onto an RGBA canvas."""
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0] + 8
    th = bbox[3] - bbox[1] + 8

    mask = Image.new("L", (tw, th), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.text((-bbox[0], -bbox[1]), text, font=font, fill=255)

    grad = Image.new("RGBA", (tw, th))
    gdraw = ImageDraw.Draw(grad)
    for y in range(th):
        t = y / max(1, th - 1)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * t)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * t)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * t)
        gdraw.line([(0, y), (tw, y)], fill=(r, g, b, 255))

    grad.putalpha(mask)
    canvas.paste(grad, (pos[0] + bbox[0], pos[1] + bbox[1]), grad)


def _draw_logo(width: int, height: int, dark_mode: bool) -> Image.Image:
    """Draw horizontal logo: official masjid.svg + 'sedekah.je' wordmark."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    icon_size = int(height * 0.86)
    icon = _render_masjid_icon(icon_size, padding_ratio=0.02)

    font = _load_font(int(height * 0.44))
    prefix = "sedekah"
    suffix = ".je"

    p_box = font.getbbox(prefix)
    s_box = font.getbbox(suffix)
    p_w = p_box[2] - p_box[0]
    s_w = s_box[2] - s_box[0]
    gap = int(height * 0.10)
    total_w = icon_size + gap + p_w + s_w

    start_x = max(int(height * 0.06), (width - total_w) // 2)
    icon_y = (height - icon_size) // 2
    img.paste(icon, (start_x, icon_y), icon)

    text_h = p_box[3] - p_box[1]
    text_x = start_x + icon_size + gap
    text_y = (height - text_h) // 2 - p_box[1]

    draw = ImageDraw.Draw(img)
    draw.text(
        (text_x, text_y),
        prefix,
        font=font,
        fill=LIGHT_TEXT if dark_mode else DARK_TEXT,
    )

    je_x = text_x + p_w + 2
    if dark_mode:
        _draw_gradient_text(img, (je_x, text_y), suffix, font, (56, 189, 248), (94, 234, 212))
    else:
        _draw_gradient_text(img, (je_x, text_y), suffix, font, (0, 125, 112), (6, 182, 212))

    return img


def main() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)

    icon_1x = _render_masjid_icon(256)
    icon_2x = _render_masjid_icon(512)
    icon_1x.save(BRAND_DIR / "icon.png")
    icon_2x.save(BRAND_DIR / "icon@2x.png")
    icon_1x.save(BRAND_DIR / "dark_icon.png")
    icon_2x.save(BRAND_DIR / "dark_icon@2x.png")

    _draw_logo(512, 160, dark_mode=False).save(BRAND_DIR / "logo.png")
    _draw_logo(1024, 320, dark_mode=False).save(BRAND_DIR / "logo@2x.png")
    _draw_logo(512, 160, dark_mode=True).save(BRAND_DIR / "dark_logo.png")
    _draw_logo(1024, 320, dark_mode=True).save(BRAND_DIR / "dark_logo@2x.png")

    sheet = Image.new("RGBA", (960, 440), (241, 245, 249, 255))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([480, 0, 960, 440], fill=(15, 23, 28, 255))

    font_lbl = _load_font(20)
    draw.text((28, 20), "Light Mode", font=font_lbl, fill=DARK_TEXT)
    draw.text((508, 20), "Dark Mode", font=font_lbl, fill=LIGHT_TEXT)

    p_icon = icon_1x.resize((128, 128), Image.Resampling.LANCZOS)
    sheet.paste(p_icon, (176, 70), p_icon)
    sheet.paste(p_icon, (656, 70), p_icon)

    light_logo = Image.open(BRAND_DIR / "logo.png").resize((420, 131), Image.Resampling.LANCZOS)
    dark_logo = Image.open(BRAND_DIR / "dark_logo.png").resize((420, 131), Image.Resampling.LANCZOS)
    sheet.paste(light_logo, (30, 240), light_logo)
    sheet.paste(dark_logo, (510, 240), dark_logo)

    preview_path = Path(
        r"C:\Users\Zubir\.gemini\antigravity\brain\e5c5e7ec-b349-4f23-89c9-967a0dee1843\brand_preview.png"
    )
    sheet.save(preview_path)
    print("Regenerated official sedekah.je brand assets and preview.")


if __name__ == "__main__":
    main()
