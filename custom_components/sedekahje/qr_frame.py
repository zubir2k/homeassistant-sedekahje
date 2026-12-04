"""Official DuitNow / Malaysia National QR framing helper for Sedekah Je."""
from __future__ import annotations

import io
from pathlib import Path
import textwrap

# Official PayNet DuitNow & e-wallet brand palette
DUITNOW_PINK = (220, 18, 82, 255)    # #DC1252
BOOST_RED = (238, 46, 36, 255)       # #EE2E24
TNG_BLUE = (1, 90, 191, 255)         # #015ABF
TOYYIB_PURPLE = (39, 8, 79, 255)     # #27084F
DARK_TEXT = (30, 41, 59, 255)
MUTED_TEXT = (71, 85, 105, 255)
WHITE = (255, 255, 255, 255)
FRONTEND_DIR = Path(__file__).parent / "frontend"
LOGO_PATH = FRONTEND_DIR / "duitnow-qr-logo.png"


def _pick_frame_style(
    supported_payment: list[str],
) -> tuple[bool, tuple[int, int, int, int], str, Path | None]:
    lower = [p.lower() for p in supported_payment]
    if "duitnow" in lower or not lower:
        return True, DUITNOW_PINK, "DuitNow QR", FRONTEND_DIR / "duitnow-qr-logo.png"
    if "tng" in lower:
        return False, TNG_BLUE, "Touch 'n Go eWallet", FRONTEND_DIR / "tng-logo.png"
    if "boost" in lower:
        return False, BOOST_RED, "Boost", FRONTEND_DIR / "boost-logo.png"
    if "toyyibpay" in lower:
        return False, TOYYIB_PURPLE, "ToyyibPay", FRONTEND_DIR / "toyyibpay-logo.png"
    return False, DARK_TEXT, lower[0].upper(), None


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _tint_qr(qr_img, color: tuple[int, int, int, int]):
    """Tint dark QR modules to the DuitNow brand color while keeping white clean."""
    from PIL import Image

    gray = qr_img.convert("L")
    colored = Image.new("RGBA", qr_img.size, WHITE)
    fg = Image.new("RGBA", qr_img.size, color)
    # Pixels darker than 128 become brand color; lighter stay white
    mask = gray.point(lambda p: 255 if p < 128 else 0, mode="L")
    colored.paste(fg, (0, 0), mask)
    return colored


def _draw_duitnow_header(draw, cx: int, top_y: int, brand_color: tuple[int, int, int, int]) -> None:
    """Draw the DuitNow teardrop 'D' mark + 'DuitNow' + 'QR' lockup."""
    # Teardrop/speech-bubble 'D' badge (4x supersampled feel via crisp vector shapes)
    r = 16
    x0, y0 = cx - r, top_y
    x1, y1 = cx + r, top_y + 2 * r
    # Rounded square with sharp bottom-left corner (classic DuitNow D shape)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=brand_color)
    draw.rectangle([x0, top_y + r, cx - 2, y1], fill=brand_color)
    # Inner white D cutout
    draw.ellipse([cx - 8, top_y + 8, cx + 8, top_y + 24], fill=WHITE)
    draw.ellipse([cx - 4, top_y + 12, cx + 4, top_y + 20], fill=brand_color)

    # "DuitNow" text
    f_bold = _load_font(15, bold=True)
    f_sub = _load_font(12, bold=False)

    p1, p2 = "Duit", "Now"
    b1 = f_bold.getbbox(p1)
    b2 = f_bold.getbbox(p2)
    w1 = b1[2] - b1[0]
    w2 = b2[2] - b2[0]
    total_w = w1 + w2 + 1
    tx = cx - total_w // 2
    ty = y1 + 5
    draw.text((tx - b1[0], ty - b1[1]), p1, font=f_bold, fill=DARK_TEXT)
    draw.text((tx + w1 + 1 - b2[0], ty - b2[1]), p2, font=f_bold, fill=brand_color)

    # "QR" subtitle
    b_qr = f_sub.getbbox("QR")
    w_qr = b_qr[2] - b_qr[0]
    draw.text((cx - w_qr // 2 - b_qr[0], ty + 18 - b_qr[1]), "QR", font=f_sub, fill=DARK_TEXT)


def frame_qr_png(
    qr_png: bytes,
    supported_payment: list[str] | None = None,
    institution_name: str = "",
) -> bytes:
    """Wrap raw QR PNG bytes in an official DuitNow / Malaysia National QR card.

    Falls back to returning ``qr_png`` unchanged if Pillow is unavailable.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return qr_png

    try:
        qr_img = Image.open(io.BytesIO(qr_png)).convert("RGBA")
    except Exception:  # noqa: BLE001
        return qr_png

    is_duitnow, brand_color, brand_label, brand_logo_path = _pick_frame_style(
        supported_payment or []
    )

    width = 360
    border_side = 16
    border_top = 16
    bottom_banner_h = 54

    # Wrap institution name (up to 2 lines)
    name_lines = textwrap.wrap(institution_name.strip().upper(), width=30)[:2] if institution_name else []
    name_block_h = (len(name_lines) * 18 + 14) if name_lines else 10

    header_block_h = 84 if is_duitnow else 74
    qr_size = 216
    qr_top_gap = 8

    inner_h = header_block_h + qr_top_gap + qr_size + name_block_h + 12
    height = border_top + inner_h + bottom_banner_h

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    outer_r = 22
    draw.rounded_rectangle([0, 0, width - 1, height - 1], radius=outer_r, fill=brand_color)
    if is_duitnow:
        # PayNet DuitNow signature: sharp 90° on bottom-left
        draw.rectangle([0, height - outer_r - 1, outer_r, height - 1], fill=brand_color)

    ix0, iy0 = border_side, border_top
    ix1, iy1 = width - border_side - 1, border_top + inner_h - 1
    inner_r = 18
    draw.rounded_rectangle([ix0, iy0, ix1, iy1], radius=inner_r, fill=WHITE)
    if is_duitnow:
        draw.rectangle([ix0, iy1 - inner_r, ix0 + inner_r, iy1], fill=WHITE)

    # Brand logo lockup at top center of white card
    if brand_logo_path and brand_logo_path.exists():
        from PIL import Image as PilImage

        logo = PilImage.open(brand_logo_path).convert("RGBA")
        max_h = 68 if is_duitnow else 52
        max_w = 220
        scale = min(max_w / logo.width, max_h / logo.height)
        target_w = max(1, int(logo.width * scale))
        target_h = max(1, int(logo.height * scale))
        logo_resized = logo.resize((target_w, target_h), PilImage.Resampling.LANCZOS)
        logo_y = iy0 + 12 + (max_h - target_h) // 2
        canvas.paste(logo_resized, ((width - target_w) // 2, logo_y), logo_resized)
    elif is_duitnow:
        _draw_duitnow_header(draw, width // 2, iy0 + 14, brand_color)
    else:
        f_top = _load_font(20, bold=True)
        tb = f_top.getbbox(brand_label)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        draw.text(
            ((width - tw) // 2 - tb[0], iy0 + 24 + (32 - th) // 2 - tb[1]),
            brand_label,
            font=f_top,
            fill=brand_color,
        )

    # QR centered, tinted to match each brand's frame color
    qr_resized = qr_img.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_final = _tint_qr(qr_resized, brand_color)
    qr_x = (width - qr_size) // 2
    qr_y = iy0 + header_block_h + qr_top_gap
    canvas.paste(qr_final, (qr_x, qr_y), qr_final)

    # Institution name below QR
    if name_lines:
        f_name = _load_font(13, bold=False)
        ny = qr_y + qr_size + 10
        for line in name_lines:
            nb = f_name.getbbox(line)
            nw = nb[2] - nb[0]
            draw.text(((width - nw) // 2 - nb[0], ny - nb[1]), line, font=f_name, fill=MUTED_TEXT)
            ny += 18

    # Bottom banner ("Malaysia National QR" for DuitNow, e-wallet name for others)
    banner_text = "Malaysia National QR" if is_duitnow else brand_label
    font_size = 22 if is_duitnow else 19
    f_nat = _load_font(font_size, bold=True)
    while font_size > 14 and (f_nat.getbbox(banner_text)[2] - f_nat.getbbox(banner_text)[0]) > (width - border_side * 2):
        font_size -= 1
        f_nat = _load_font(font_size, bold=True)
    nat_b = f_nat.getbbox(banner_text)
    nat_w = nat_b[2] - nat_b[0]
    nat_h = nat_b[3] - nat_b[1]
    nat_x = (width - nat_w) // 2 - nat_b[0]
    nat_y = border_top + inner_h + (bottom_banner_h - nat_h) // 2 - nat_b[1]
    draw.text((nat_x, nat_y), banner_text, font=f_nat, fill=WHITE)

    out = io.BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue()
