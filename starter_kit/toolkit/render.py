"""Resumable frame-by-frame render loop against Roblox Studio.

Names frames by global index (00000.jpg ...) so fixes can re-render any slice.
Always restores CameraType = Fixed and EditQualityLevel = Automatic on exit.

Usage:
    python render.py <story_dir> --t0 0 --t1 12.5 [--fps 30] [--place Place2]
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from studio_client import StudioClient


def parse_cam(res: str):
    parts = [float(x) for x in res.strip().strip('"').split(",")]
    if len(parts) == 6:
        return parts[:3], parts[3:6]
    return None, None


def render_range(story_dir: Path, t0: float, t1: float, fps: int = 30,
                 place: str | None = None, overwrite: bool = False) -> None:
    frames_dir = story_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    i0 = max(0, int(round(t0 * fps)))
    i1 = int(round(t1 * fps))
    total = max(0, i1 - i0)
    print(f"Rendering frames {i0}..{i1 - 1} ({total} frames, {t0:.2f}-{t1:.2f}s @ {fps} fps)")

    start = time.time()
    rendered = 0
    with StudioClient(place) as sc:
        sc.luau("settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21")
        try:
            # Warm-up frame so swapped face textures are guaranteed ready
            res0 = sc.luau(f"local r = _G.ITT_Frame({i0 / fps:.4f}); task.wait(0.05); return r")
            cp0, lk0 = parse_cam(res0)
            sc.capture(frames_dir / "_warmup.jpg", cam_pos=cp0, look_at=lk0)
            for i in range(i0, i1):
                out = frames_dir / f"{i:05d}.jpg"
                if out.exists() and out.stat().st_size > 1000 and not overwrite:
                    continue
                t = i / fps
                res = sc.luau(f"local r = _G.ITT_Frame({t:.4f}); task.wait(0.03); return r")
                cp, lk = parse_cam(res)
                sc.capture(out, cam_pos=cp, look_at=lk)
                rendered += 1
                if rendered % 30 == 0 or i == i1 - 1:
                    elapsed = time.time() - start
                    rate = rendered / max(0.01, elapsed)
                    rem = (i1 - 1 - i) / max(0.01, rate)
                    print(f"  [{i}/{i1 - 1}] {t:.2f}s | {rate:.2f} fps | eta {rem:.0f}s", flush=True)
        finally:
            sc.restore_camera()

    print(f"Done: rendered {rendered} frames in {time.time() - start:.1f}s -> {frames_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--place", default=None)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    render_range(Path(args.story_dir), args.t0, args.t1, args.fps, args.place, args.overwrite)
