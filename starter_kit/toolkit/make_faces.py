"""Generate our own crisp 1024x1024 transparent R6 face PNGs and install them
into Roblox Studio's content/textures/itt_faces/ folder (no uploads required).

Follows references/characters_and_faces.md:
- Features inside middle ~70%
- Eyes at ~42% height, mouth at ~64% height
- Thick strokes drawn as filled polygons/rounded shapes, never jagged wide lines
- Both male and female variants (subtle lashes + finer brows for female)
- Includes contact sheet preview so faces can be checked at phone size.
"""
from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from studio_client import find_studio_textures_dir

SZ = 1024
SS = 2  # 2x supersampling for silky anti-aliased edges
W = SZ * SS
INK = (26, 22, 24, 255)
WHITE = (255, 255, 255, 255)
RED = (218, 56, 62, 255)
PINK = (242, 138, 152, 185)
TEAR = (108, 198, 255, 235)
SWEAT = (130, 212, 255, 240)
DARK_MOUTH = (82, 26, 30, 255)
TONGUE = (232, 92, 108, 255)


def p(x: float, y: float) -> tuple[float, float]:
    return (x * W, y * W)


def thick_curve(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], width: float, fill=INK):
    """Draw a smooth rounded polyline using circles at joints and quads along segments."""
    r = width * W * 0.5
    coords = [p(x, y) for x, y in pts]
    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1e-4:
            continue
        nx, ny = -dy / dist * r, dx / dist * r
        draw.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], fill=fill)
    for x, y in coords:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def arc_pts(cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, steps: int = 24):
    out = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        out.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
    return out


def draw_oval_eye(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float,
                  pupil_dx=0.0, pupil_dy=0.0, female=False, lid_top=0.0, lid_bot=0.0,
                  highlight=True, sclera=False, pupil_scale=1.0):
    if sclera:
        draw.ellipse((p(cx - rx, cy - ry), p(cx + rx, cy + ry)), fill=WHITE, outline=INK, width=int(0.012 * W))
        prx, pry = rx * 0.42 * pupil_scale, ry * 0.42 * pupil_scale
        pcx, pcy = cx + pupil_dx, cy + pupil_dy
        draw.ellipse((p(pcx - prx, pcy - pry), p(pcx + prx, pcy + pry)), fill=INK)
        if highlight and pupil_scale >= 0.45:
            hr = prx * 0.36
            draw.ellipse((p(pcx - prx * 0.3 - hr, pcy - pry * 0.35 - hr), p(pcx - prx * 0.3 + hr, pcy - pry * 0.35 + hr)), fill=WHITE)
    else:
        ex, ey = cx + pupil_dx * 0.25, cy + pupil_dy * 0.25
        draw.ellipse((p(ex - rx, ey - ry), p(ex + rx, ey + ry)), fill=INK)
        if highlight:
            hrx, hry = rx * 0.34, ry * 0.28
            hx, hy = ex - rx * 0.24, ey - ry * 0.28
            draw.ellipse((p(hx - hrx, hy - hry), p(hx + hrx, hy + hry)), fill=WHITE)
    # Eyelid clip (transparent erase not needed if drawn over white sclera or skipped on dot eyes)
    if lid_top > 0 and sclera:
        draw.rectangle((p(cx - rx - 0.01, cy - ry - 0.01), p(cx + rx + 0.01, cy - ry + 2 * ry * lid_top)), fill=(0, 0, 0, 0))
        thick_curve(draw, [(cx - rx, cy - ry + 2 * ry * lid_top), (cx + rx, cy - ry + 2 * ry * lid_top)], 0.018)
    if female:
        side = -1 if cx < 0.5 else 1
        lx0, ly0 = cx + side * rx * 0.85, cy - ry * 0.45
        thick_curve(draw, [(lx0, ly0), (lx0 + side * 0.032, ly0 - 0.022)], 0.014)
        thick_curve(draw, [(lx0 - side * 0.01, ly0 - 0.028), (lx0 + side * 0.022, ly0 - 0.052)], 0.012)


def draw_brow(draw: ImageDraw.ImageDraw, cx: float, cy: float, half_w: float, tilt: float, arch: float = 0.0, width: float = 0.026):
    """tilt > 0 slopes down toward center (angry) for left eye; we mirror automatically by cx."""
    side = -1 if cx < 0.5 else 1
    inner_x = cx - side * half_w
    outer_x = cx + side * half_w
    inner_y = cy + tilt
    outer_y = cy - tilt * 0.5
    mid_y = (inner_y + outer_y) * 0.5 - arch
    pts = [
        (outer_x, outer_y),
        (cx, mid_y),
        (inner_x, inner_y),
    ]
    thick_curve(draw, pts, width)


def draw_blush(draw: ImageDraw.ImageDraw, y=0.55):
    for cx in (0.28, 0.72):
        draw.ellipse((p(cx - 0.065, y - 0.028), p(cx + 0.065, y + 0.028)), fill=PINK)


def draw_sweat(draw: ImageDraw.ImageDraw, cx=0.77, cy=0.33, s=1.0):
    pts = [(cx, cy - 0.048 * s), (cx + 0.028 * s, cy + 0.012 * s), (cx, cy + 0.042 * s), (cx - 0.028 * s, cy + 0.012 * s)]
    draw.polygon([p(x, y) for x, y in pts], fill=SWEAT, outline=INK)
    draw.ellipse((p(cx - 0.024 * s, cy - 0.002 * s), p(cx + 0.024 * s, cy + 0.044 * s)), fill=SWEAT)
    draw.ellipse((p(cx - 0.011 * s, cy + 0.002 * s), p(cx - 0.002 * s, cy + 0.018 * s)), fill=WHITE)


def draw_open_mouth(draw: ImageDraw.ImageDraw, cx=0.5, cy=0.645, rx=0.10, ry=0.065, teeth=True, tongue=True):
    draw.ellipse((p(cx - rx, cy - ry), p(cx + rx, cy + ry)), fill=DARK_MOUTH, outline=INK, width=int(0.014 * W))
    if tongue:
        draw.chord((p(cx - rx * 0.75, cy - ry * 0.1), p(cx + rx * 0.75, cy + ry * 0.95)), 0, 180, fill=TONGUE)
    if teeth:
        draw.rectangle((p(cx - rx * 0.65, cy - ry * 0.85), p(cx + rx * 0.65, cy - ry * 0.42)), fill=WHITE)
    draw.ellipse((p(cx - rx, cy - ry), p(cx + rx, cy + ry)), outline=INK, width=int(0.014 * W))


def draw_smile_fill(draw: ImageDraw.ImageDraw, cx=0.5, cy=0.61, rx=0.135, ry=0.105, fill=WHITE):
    box = (p(cx - rx, cy - ry), p(cx + rx, cy + ry))
    draw.chord(box, 0, 180, fill=fill, outline=INK, width=int(0.015 * W))


def make_face(name: str, female: bool = False) -> Image.Image:
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lx, rx = 0.365, 0.635
    ey = 0.43
    bw = 0.020 if female else 0.027
    erx, ery = (0.044, 0.056) if female else (0.042, 0.054)

    def std_eyes(pdx=0.0, pdy=0.0, scale=1.0, sclera=False, pscale=1.0):
        draw_oval_eye(d, lx, ey, erx * scale, ery * scale, pdx, pdy, female=female, sclera=sclera, pupil_scale=pscale)
        draw_oval_eye(d, rx, ey, erx * scale, ery * scale, pdx, pdy, female=female, sclera=sclera, pupil_scale=pscale)

    def std_brows(tilt=0.0, arch=0.010, dy=0.0, hw=0.068):
        draw_brow(d, lx, ey - 0.115 + dy, hw, tilt, arch, bw)
        draw_brow(d, rx, ey - 0.115 + dy, hw, tilt, arch, bw)

    if name == "neutral":
        std_eyes()
        std_brows(0.0, 0.008)
        thick_curve(d, arc_pts(0.5, 0.615, 0.088, 0.048, 25, 155), 0.020)
    elif name == "talk_a":
        std_eyes()
        std_brows(-0.004, 0.012, -0.004)
        draw_open_mouth(d, 0.5, 0.648, 0.068, 0.044, teeth=True, tongue=True)
    elif name == "talk_b":
        std_eyes()
        std_brows(-0.005, 0.014, -0.006)
        draw_open_mouth(d, 0.5, 0.646, 0.095, 0.032, teeth=True, tongue=False)
    elif name == "talk_c":
        std_eyes()
        std_brows(0.0, 0.010)
        d.ellipse((p(0.5 - 0.042, 0.65 - 0.042), p(0.5 + 0.042, 0.65 + 0.042)), fill=DARK_MOUTH, outline=INK, width=int(0.014 * W))
    elif name == "blink":
        std_brows(0.0, 0.006, 0.010)
        thick_curve(d, arc_pts(lx, ey + 0.005, 0.052, 0.022, 10, 170), 0.020)
        thick_curve(d, arc_pts(rx, ey + 0.005, 0.052, 0.022, 10, 170), 0.020)
        thick_curve(d, arc_pts(0.5, 0.615, 0.085, 0.045, 25, 155), 0.020)
    elif name == "smile":
        std_eyes()
        std_brows(-0.006, 0.016, -0.008)
        thick_curve(d, arc_pts(0.5, 0.595, 0.125, 0.082, 20, 160), 0.022)
    elif name == "grin":
        std_eyes(scale=1.05)
        std_brows(-0.008, 0.020, -0.014)
        draw_smile_fill(d, 0.5, 0.615, 0.14, 0.095, fill=WHITE)
    elif name == "happy":
        std_brows(-0.008, 0.020, -0.018)
        thick_curve(d, arc_pts(lx, ey + 0.015, 0.054, 0.042, 195, 345), 0.023)
        thick_curve(d, arc_pts(rx, ey + 0.015, 0.054, 0.042, 195, 345), 0.023)
        draw_blush(d, 0.55)
        draw_smile_fill(d, 0.5, 0.605, 0.135, 0.095, fill=DARK_MOUTH)
        d.chord((p(0.5 - 0.09, 0.595), p(0.5 + 0.09, 0.695)), 0, 180, fill=TONGUE)
        d.chord((p(0.5 - 0.135, 0.510), p(0.5 + 0.135, 0.700)), 0, 180, outline=INK, width=int(0.015 * W))
    elif name == "laugh":
        std_brows(-0.010, 0.022, -0.020)
        thick_curve(d, [(lx - 0.050, ey - 0.024), (lx + 0.032, ey + 0.004), (lx - 0.045, ey + 0.034)], 0.023)
        thick_curve(d, [(rx + 0.050, ey - 0.024), (rx - 0.032, ey + 0.004), (rx + 0.045, ey + 0.034)], 0.023)
        draw_smile_fill(d, 0.5, 0.605, 0.155, 0.120, fill=DARK_MOUTH)
        d.chord((p(0.5 - 0.11, 0.615), p(0.5 + 0.11, 0.720)), 0, 180, fill=TONGUE)
        d.rectangle((p(0.5 - 0.12, 0.605), p(0.5 + 0.12, 0.635)), fill=WHITE)
        d.chord((p(0.5 - 0.155, 0.485), p(0.5 + 0.155, 0.725)), 0, 180, outline=INK, width=int(0.015 * W))
    elif name == "smug":
        draw_brow(d, lx, ey - 0.110, 0.068, 0.016, 0.008, bw)
        draw_brow(d, rx, ey - 0.132, 0.068, -0.016, 0.022, bw)
        draw_oval_eye(d, lx, ey + 0.01, erx, ery * 0.72, 0.012, 0.0, female=female)
        draw_oval_eye(d, rx, ey + 0.01, erx, ery * 0.72, 0.012, 0.0, female=female)
        thick_curve(d, [(0.39, 0.648), (0.50, 0.662), (0.605, 0.612)], 0.022)
    elif name == "side_eye":
        std_brows(0.008, 0.004, 0.008)
        std_eyes(pdx=0.042, pdy=0.0, sclera=True, pscale=0.95)
        thick_curve(d, [(0.42, 0.648), (0.58, 0.638)], 0.020)
    elif name == "bored":
        std_brows(0.0, 0.0, 0.026)
        draw_oval_eye(d, lx, ey + 0.016, erx, ery * 0.62, 0.0, 0.0, female=female, highlight=False)
        draw_oval_eye(d, rx, ey + 0.016, erx, ery * 0.62, 0.0, 0.0, female=female, highlight=False)
        thick_curve(d, [(0.41, 0.648), (0.59, 0.648)], 0.020)
    elif name == "worried":
        std_eyes(pdx=0.0, pdy=0.008, scale=1.08)
        std_brows(-0.036, 0.010, -0.008)
        draw_sweat(d, 0.77, 0.34, 0.9)
        thick_curve(d, [(0.39, 0.678), (0.45, 0.645), (0.50, 0.662), (0.55, 0.645), (0.61, 0.678)], 0.021)
    elif name == "sad":
        std_eyes(pdy=0.012, scale=1.05)
        std_brows(-0.038, 0.006, 0.004)
        thick_curve(d, arc_pts(0.5, 0.715, 0.105, 0.072, 205, 335), 0.022)
    elif name == "cry":
        std_brows(-0.042, 0.004, 0.006)
        draw_oval_eye(d, lx, ey, erx * 1.15, ery * 1.15, 0, 0.01, female=female, sclera=True, pupil_scale=0.8)
        draw_oval_eye(d, rx, ey, erx * 1.15, ery * 1.15, 0, 0.01, female=female, sclera=True, pupil_scale=0.8)
        d.rectangle((p(lx - 0.020, ey + 0.052), p(lx + 0.020, 0.68)), fill=TEAR)
        d.rectangle((p(rx - 0.020, ey + 0.052), p(rx + 0.020, 0.68)), fill=TEAR)
        draw_open_mouth(d, 0.5, 0.665, 0.095, 0.068, teeth=False, tongue=True)
    elif name == "angry":
        std_eyes(scale=0.95)
        std_brows(0.042, 0.0, 0.012)
        thick_curve(d, arc_pts(0.5, 0.710, 0.105, 0.062, 205, 335), 0.023)
    elif name == "furious":
        std_eyes(scale=1.1, sclera=True, pscale=0.55)
        std_brows(0.058, 0.0, 0.016)
        d.rounded_rectangle((p(0.38, 0.605), p(0.62, 0.705)), radius=int(0.025 * W), fill=WHITE, outline=INK, width=int(0.016 * W))
        thick_curve(d, [(0.39, 0.655), (0.61, 0.655)], 0.012)
        for tx in (0.44, 0.50, 0.56):
            thick_curve(d, [(tx, 0.61), (tx, 0.70)], 0.010)
    elif name == "shocked":
        std_brows(-0.012, 0.028, -0.048)
        draw_oval_eye(d, lx, ey, erx * 1.48, ery * 1.38, 0, 0, female=female, sclera=True, pupil_scale=0.35)
        draw_oval_eye(d, rx, ey, erx * 1.48, ery * 1.38, 0, 0, female=female, sclera=True, pupil_scale=0.35)
        draw_open_mouth(d, 0.5, 0.672, 0.108, 0.092, teeth=True, tongue=True)
    elif name == "scared":
        std_brows(-0.040, 0.016, -0.032)
        draw_oval_eye(d, lx, ey, erx * 1.35, ery * 1.25, 0, 0.008, female=female, sclera=True, pupil_scale=0.40)
        draw_oval_eye(d, rx, ey, erx * 1.35, ery * 1.25, 0, 0.008, female=female, sclera=True, pupil_scale=0.40)
        draw_sweat(d, 0.79, 0.30, 1.05)
        d.rounded_rectangle((p(0.39, 0.625), p(0.61, 0.705)), radius=int(0.022 * W), fill=WHITE, outline=INK, width=int(0.015 * W))
        thick_curve(d, [(0.40, 0.665), (0.45, 0.650), (0.50, 0.672), (0.55, 0.650), (0.60, 0.665)], 0.012)
    elif name == "surprised":
        std_brows(-0.008, 0.026, -0.038)
        std_eyes(scale=1.22, sclera=True, pscale=0.68)
        d.ellipse((p(0.5 - 0.058, 0.665 - 0.064), p(0.5 + 0.058, 0.665 + 0.064)), fill=DARK_MOUTH, outline=INK, width=int(0.015 * W))
    elif name == "suspicious":
        draw_brow(d, lx, ey - 0.102, 0.068, 0.024, 0.0, bw)
        draw_brow(d, rx, ey - 0.130, 0.068, -0.010, 0.024, bw)
        draw_oval_eye(d, lx, ey + 0.014, erx * 1.05, ery * 0.56, 0.015, 0.0, female=female)
        draw_oval_eye(d, rx, ey + 0.014, erx * 1.05, ery * 0.56, 0.015, 0.0, female=female)
        thick_curve(d, [(0.42, 0.652), (0.58, 0.634)], 0.021)
    elif name == "determined":
        std_eyes(scale=0.98)
        std_brows(0.030, 0.004, 0.006)
        thick_curve(d, [(0.40, 0.638), (0.50, 0.650), (0.60, 0.625)], 0.022)
    elif name == "nervous":
        std_eyes(pdx=-0.018, pdy=0.0, scale=1.05, sclera=True, pscale=0.72)
        std_brows(-0.032, 0.012, -0.012)
        draw_sweat(d, 0.78, 0.32, 1.0)
        d.rounded_rectangle((p(0.40, 0.622), p(0.60, 0.686)), radius=int(0.022 * W), fill=WHITE, outline=INK, width=int(0.015 * W))
        for tx in (0.45, 0.50, 0.55):
            thick_curve(d, [(tx, 0.624), (tx, 0.684)], 0.010)
    elif name == "confused":
        draw_brow(d, lx, ey - 0.106, 0.068, 0.020, 0.004, bw)
        draw_brow(d, rx, ey - 0.140, 0.068, -0.018, 0.024, bw)
        std_eyes(pdx=0.01, pdy=-0.008)
        thick_curve(d, [(0.40, 0.662), (0.46, 0.638), (0.52, 0.660), (0.59, 0.632)], 0.021)
    elif name == "embarrassed":
        std_brows(-0.030, 0.014, -0.010)
        std_eyes(pdx=0.016, pdy=0.012)
        draw_blush(d, 0.545)
        draw_sweat(d, 0.77, 0.34, 0.9)
        thick_curve(d, arc_pts(0.5, 0.625, 0.082, 0.040, 25, 155), 0.020)
    elif name == "shout":
        std_brows(0.036, 0.0, 0.006)
        std_eyes(scale=1.18, sclera=True, pscale=0.58)
        draw_open_mouth(d, 0.5, 0.665, 0.130, 0.105, teeth=True, tongue=True)
    elif name == "dead":
        std_brows(0.0, 0.0, 0.014)
        for cx in (lx, rx):
            thick_curve(d, [(cx - 0.042, ey - 0.042), (cx + 0.042, ey + 0.042)], 0.022)
            thick_curve(d, [(cx + 0.042, ey - 0.042), (cx - 0.042, ey + 0.042)], 0.022)
        thick_curve(d, [(0.42, 0.655), (0.58, 0.655)], 0.021)
    else:
        raise ValueError(f"Unknown face: {name}")

    return img.resize((SZ, SZ), Image.Resampling.LANCZOS)


FACES = [
    "neutral", "talk_a", "talk_b", "talk_c", "blink",
    "smile", "grin", "happy", "laugh", "smug",
    "side_eye", "bored", "worried", "sad", "cry",
    "angry", "furious", "shocked", "scared", "surprised",
    "suspicious", "determined", "nervous", "confused", "embarrassed",
    "shout", "dead",
]


def build_all(out_dir: Path, install_to_studio: bool = True) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for variant, fem in (("m", False), ("f", True)):
        for name in FACES:
            im = make_face(name, female=fem)
            im.save(out_dir / f"{variant}_{name}.png")

    # Phone-size verification sheet (male + female rows on warm skin-tone background)
    cell = 136
    cols = 7
    rows = (len(FACES) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell * 2 + 40), (236, 204, 152))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
    for v_idx, (variant, label) in enumerate((("m", "MALE"), ("f", "FEMALE"))):
        y_off = v_idx * (rows * cell + 20)
        dr.text((8, y_off + 2), label, fill=(20, 20, 20), font=font)
        for i, name in enumerate(FACES):
            r, c = divmod(i, cols)
            x, y = c * cell, y_off + 20 + r * cell
            dr.rectangle((x + 4, y + 4, x + cell - 4, y + cell - 24), fill=(242, 206, 148), outline=(180, 146, 98))
            face = Image.open(out_dir / f"{variant}_{name}.png").resize((cell - 16, cell - 16), Image.Resampling.LANCZOS)
            sheet.paste(face, (x + 8, y + 2), face)
            dr.text((x + 8, y + cell - 20), name, fill=(30, 30, 30), font=font)
    sheet_path = out_dir / "_face_sheet.png"
    sheet.save(sheet_path)
    print(f"Generated {len(FACES) * 2} faces -> {out_dir} (sheet: {sheet_path})")

    if install_to_studio:
        tex_dir = find_studio_textures_dir() / "itt_faces"
        tex_dir.mkdir(parents=True, exist_ok=True)
        for png in out_dir.glob("[mf]_*.png"):
            shutil.copy2(png, tex_dir / png.name)
        print(f"Installed faces to {tex_dir}")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "assets" / "faces"
    build_all(out, install_to_studio=True)
