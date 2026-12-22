"""Quality report on a finished MP4: resolution, fps, saturation, brightness,
flash/black frame count, loudness, plus a 0.25s opening strip sheet.

Usage:
    python report.py <video.mp4> <out_dir>
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def find_bin(name: str) -> str:
    b = shutil.which(name)
    if b:
        return b
    local = os.environ.get("LOCALAPPDATA", "")
    cands = list(Path(local, "Microsoft", "WinGet", "Packages").glob(f"Gyan.FFmpeg*/ffmpeg-*/bin/{name}.exe"))
    if cands:
        cands.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return str(cands[0])
    raise FileNotFoundError(f"{name} not found")


def inspect_video(video_path: Path, out_dir: Path) -> dict:
    ff = find_bin("ffmpeg")
    fp = find_bin("ffprobe")
    out_dir.mkdir(parents=True, exist_ok=True)

    probe = json.loads(subprocess.check_output([
        fp, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video_path)
    ]).decode("utf-8"))
    vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
    dur = float(probe["format"]["duration"])
    num, den = map(int, vs["r_frame_rate"].split("/"))
    fps = num / max(1, den)

    # Inspect every frame for blackouts. Keep only a small sample for color.
    check = subprocess.run([
        ff, "-nostats", "-v", "info", "-i", str(video_path), "-an",
        "-vf", "scale=90:160,blackframe=amount=98:threshold=28", "-f", "null", "-",
    ], check=True, capture_output=True, text=True)
    black_indices = [int(n) for n in re.findall(r"frame:(\d+) pblack:", check.stderr)]
    raw = subprocess.check_output([
        ff, "-v", "error", "-i", str(video_path),
        "-vf", "fps=5,scale=180:320", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 320, 180, 3).astype(np.float32) / 255.0
    sats = []
    brights = []
    black_frames = 0
    for f in arr:
        mx = f.max(axis=2)
        mn = f.min(axis=2)
        sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
        sats.append(float(np.mean(sat)))
        b = float(np.mean(mx))
        brights.append(b)
        if b < 0.03:
            black_frames += 1

    # Loudness (ebur128)
    loud_p = subprocess.run(
        [ff, "-nostats", "-i", str(video_path), "-vn", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m_i = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", loud_p.stderr)
    m_tp = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", loud_p.stderr)
    lufs = float(m_i.group(1)) if m_i else None
    peak = float(m_tp.group(1)) if m_tp else None

    # Opening 3s strip at 0.25s steps
    strip_dir = out_dir / "_strip_tmp"
    strip_dir.mkdir(exist_ok=True)
    for f in strip_dir.glob("*.jpg"):
        f.unlink()
    subprocess.check_call([
        ff, "-y", "-v", "error", "-t", "3.0", "-i", str(video_path),
        "-vf", "fps=4,scale=216:384", str(strip_dir / "f_%02d.jpg"),
    ])
    tiles = sorted(strip_dir.glob("f_*.jpg"))[:12]
    if tiles:
        tw, th = 216, 384
        cols = 6
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 22) + 4), (20, 20, 24))
        dr = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 13)
        except Exception:
            font = ImageFont.load_default()
        for i, tp in enumerate(tiles):
            r, c = divmod(i, cols)
            x, y = 4 + c * (tw + 4), 4 + r * (th + 22)
            sheet.paste(Image.open(tp), (x, y))
            dr.text((x + 4, y + th + 2), f"{i * 0.25:.2f}s", fill=(235, 235, 235), font=font)
        sheet.save(out_dir / "opening_strip.png")

    report = {
        "file": str(video_path),
        "resolution": f"{vs['width']}x{vs['height']}",
        "fps": round(fps, 2),
        "duration_s": round(dur, 2),
        "frames": int(vs["nb_frames"]) if vs.get("nb_frames", "").isdigit() else None,
        "black_frame_indices": black_indices,
        "size_mb": round(video_path.stat().st_size / 1e6, 2),
        "median_saturation": round(float(np.median(sats)), 3),
        "mean_brightness": round(float(np.mean(brights)), 3),
        "black_frames_sampled": black_frames,
        "loudness_lufs": lufs,
        "true_peak_dbfs": peak,
        "opening_strip": str(out_dir / "opening_strip.png"),
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    inspect_video(Path(sys.argv[1]), Path(sys.argv[2]))
