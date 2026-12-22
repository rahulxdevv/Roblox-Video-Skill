"""Capture a contact sheet of key frames from Studio using the pure frame(t) function.

Usage:
    python stills.py <story_dir> <out_sheet.png> <t1,t2,t3,...> [--place Place2] [--cols 4]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

from studio_client import StudioClient


def crop_916(img: Image.Image) -> Image.Image:
    w, h = img.size
    target_w = int(round(h * 9 / 16))
    if target_w <= w:
        x0 = (w - target_w) // 2
        return img.crop((x0, 0, x0 + target_w, h))
    target_h = int(round(w * 16 / 9))
    y0 = (h - target_h) // 2
    return img.crop((0, y0, w, y0 + target_h))


def parse_cam(res: str):
    parts = [float(x) for x in res.strip().strip('"').split(",")]
    if len(parts) == 6:
        return parts[:3], parts[3:6]
    return None, None


def capture_stills(story_dir: Path, out_sheet: Path, times: list[float], place: str | None = None,
                   cols: int = 4, warmup: bool = True, labels: list[str] | None = None) -> Path:
    stills_dir = story_dir / "stills"
    stills_dir.mkdir(parents=True, exist_ok=True)
    imgs: list[tuple[float, str, Image.Image]] = []

    with StudioClient(place) as sc:
        sc.luau("settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21")
        try:
            if warmup and times:
                res0 = sc.luau(f"local r = _G.ITT_Frame({times[0]:.4f}); task.wait(0.05); return r")
                cp0, lk0 = parse_cam(res0)
                sc.capture(stills_dir / "_warmup.jpg", cam_pos=cp0, look_at=lk0)
            for idx, t in enumerate(times):
                res = sc.luau(f"local r = _G.ITT_Frame({t:.4f}); task.wait(0.05); return r")
                cp, lk = parse_cam(res)
                p = stills_dir / f"s_{idx:02d}_{t:.2f}.jpg"
                sc.capture(p, cam_pos=cp, look_at=lk)
                im = crop_916(Image.open(p).convert("RGB"))
                if max(ImageStat.Stat(im.resize((32, 32))).stddev) < 5:
                    raise RuntimeError(f"Blank Studio viewport at {t:.2f}s. Check that Studio is unminimized.")
                lbl = labels[idx] if labels and idx < len(labels) else f"t={t:.2f}s"
                imgs.append((t, lbl, im))
                print(f"Captured {lbl} ({res})")
        finally:
            sc.restore_camera()

    if not imgs:
        raise RuntimeError("No stills captured")

    # Assemble compact ~1400 px wide sheet
    tile_w = max(240, min(360, 1400 // min(cols, len(imgs))))
    tile_h = int(round(tile_w * 16 / 9))
    pad = 8
    label_h = 26
    n_cols = min(cols, len(imgs))
    n_rows = math.ceil(len(imgs) / n_cols)
    sheet = Image.new("RGB", (n_cols * (tile_w + pad) + pad, n_rows * (tile_h + label_h + pad) + pad), (22, 24, 28))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    for i, (t, lbl, im) in enumerate(imgs):
        r, c = divmod(i, n_cols)
        x = pad + c * (tile_w + pad)
        y = pad + r * (tile_h + label_h + pad)
        sheet.paste(im.resize((tile_w, tile_h), Image.Resampling.LANCZOS), (x, y))
        dr.text((x + 4, y + tile_h + 4), f"{lbl}  ({t:.2f}s)", fill=(235, 238, 245), font=font)

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet)
    print(f"Saved sheet -> {out_sheet} ({sheet.size[0]}x{sheet.size[1]})")
    return out_sheet


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("out_sheet")
    ap.add_argument("times")
    ap.add_argument("--place", default=None)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--labels", default=None)
    args = ap.parse_args()
    ts = [float(x) for x in args.times.split(",") if x.strip()]
    lbls = args.labels.split("|") if args.labels else None
    capture_stills(Path(args.story_dir), Path(args.out_sheet), ts, args.place, args.cols, labels=lbls)
