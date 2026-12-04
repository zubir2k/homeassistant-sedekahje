"""DuitNow / e-wallet QR framing helper for Sedekah Je."""
from __future__ import annotations

import io
import logging

_LOGGER = logging.getLogger(__name__)

# Brand frame colors matching sedekah.je
DUITNOW_PINK = (237, 44, 103, 255)   # #ED2C67
BOOST_ORANGE = (234, 88, 12, 255)    # #EA580C
TNG_BLUE = (0, 94, 184, 255)         # #005EB8
WHITE = (255, 255, 255, 255)


def _pick_frame_style(supported_payment: list[str]) -> tuple[tuple[int, int, int, int], str]:
    lower = [p.lower() for p in supported_payment]
    if "duitnow" in lower or not lower:
        return DUITNOW_PINK, "DuitNow QR"
    if "tng" in lower:
        return TNG_BLUE, "TNG eWallet QR"
    if "boost" in lower:
        return BOOST_ORANGE, "Boost QR"
    return DUITNOW_PINK, "DuitNow QR"


def frame_qr_png(
    qr_png: bytes,
    supported_payment: list[str] | None = None,
) -> bytes:
    """Wrap raw QR PNG bytes in a clean DuitNow-style rounded frame.

    Falls back to returning ``qr_png`` unchanged if Pillow is unavailable.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return qr_png

    try:
        qr_img = Image.open(io.BytesIO(qr_png)).convert("RGBA")
    except Exception:  # noqa: BLE001
        return qr_png

    frame_color, label = _pick_frame_style(supported_payment or [])

    # Target a crisp, notification-friendly size (340px wide)
    qr_size = 264
    qr_resized = qr_img.resize((qr_size, qr_size), Image.Resampling.NEAREST)

    pad_x = 20
    header_h = 48
    pad_bottom = 20
    inner_pad = 12

    inner_box_size = qr_size + inner_pad * 2
    width = inner_box_size + pad_x * 2
    height = header_h + inner_box_size + pad_bottom

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Outer rounded brand frame
    draw.rounded_rectangle([0, 0, width - 1, height - 1], radius=24, fill=frame_color)

    # Top white pill / badge for DuitNow QR
    font = None
    for font_path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        try:
            font = ImageFont.truetype(font_path, 16)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = font.getbbox(label)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (width - tw) // 2 - bbox[0]
    ty = (header_h - th) // 2 - bbox[1] + 2
    draw.text((tx, ty), label, font=font, fill=WHITE)

    # Inner white rounded card with QR
    bx0, by0 = pad_x, header_h
    bx1, by1 = width - pad_x - 1, header_h + inner_box_size - 1
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=16, fill=WHITE)

    canvas.paste(qr_resized, (bx0 + inner_pad, by0 + inner_pad), qr_resized)

    out = io.BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue()
