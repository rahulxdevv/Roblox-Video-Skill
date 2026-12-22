"""Assemble rendered frames + mixed audio + bold lower-third captions (1-3 words,
current spoken word in yellow) into a 1080x1920 30 fps H.264 MP4 normalized to -15 LUFS,
plus a compact phone preview copy.

Usage:
    python assemble.py <story_dir> --out out/place1.mp4 [--t0 0] [--t1 12.5] [--fps 30]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont


def find_ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    local = os.environ.get("LOCALAPPDATA", "")
    cands = list(Path(local, "Microsoft", "WinGet", "Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))
    if cands:
        cands.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return str(cands[0])
    raise FileNotFoundError("ffmpeg not found")


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in (
        r"C:\Windows\Fonts\seguibl.ttf",
        r"C:\Windows\Fonts\ariblk.ttf",
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def chunk_words(words: list[dict], max_words: int = 3) -> list[dict]:
    """Break words into punchy 1-3 word caption chunks, splitting at punctuation."""
    chunks: list[dict] = []
    cur: list[dict] = []
    for w in words:
        cur.append(w)
        txt = w["w"].strip()
        end_punct = txt.endswith((".", "!", "?", ",", ";", ":", '"', '."', '!"', '?"'))
        if len(cur) >= max_words or end_punct:
            chunks.append({"words": cur, "s": cur[0]["s"], "e": cur[-1]["e"]})
            cur = []
    if cur:
        chunks.append({"words": cur, "s": cur[0]["s"], "e": cur[-1]["e"]})
    # Verify every word appears exactly once
    flat = [w["w"] for c in chunks for w in c["words"]]
    orig = [w["w"] for w in words]
    assert flat == orig, "Caption chunking lost or duplicated a word!"
    return chunks


def draw_caption(img: Image.Image, t: float, chunks: list[dict], font: ImageFont.FreeTypeFont,
                 caption_y: float = .755) -> None:
    active = None
    # At a phrase boundary the new words take priority over the old fade tail.
    for c in reversed(chunks):
        if c["s"] - 0.04 <= t <= c["e"] + 0.14:
            active = c
            break
    if not active:
        return
    dr = ImageDraw.Draw(img)
    W, H = img.size
    texts = [w["w"].upper() for w in active["words"]]
    # Leave room for the stroke and phone-player safe margins on long phrases.
    line_width = dr.textlength(" ".join(texts), font=font)
    if line_width > W * .87:
        font = font.font_variant(size=max(1, int(font.size * W * .87 / line_width)))
    space_w = dr.textlength(" ", font=font)
    widths = [dr.textlength(txt, font=font) for txt in texts]
    total_w = sum(widths) + space_w * max(0, len(texts) - 1)
    x = (W - total_w) * 0.5
    y = int(H * caption_y)
    stroke = max(5, int(font.size * 0.11))

    for w, txt, ww in zip(active["words"], texts, widths):
        is_now = (w["s"] - 0.03 <= t <= w["e"] + 0.06)
        fill = (255, 228, 66) if is_now else (255, 255, 255)
        dr.text((x + 3, y + 5), txt, font=font, fill=(0, 0, 0, 210), stroke_width=stroke, stroke_fill=(0, 0, 0))
        dr.text((x, y), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=(15, 16, 20))
        x += ww + space_w


def crop_scale_916(img: Image.Image, out_w: int = 1080, out_h: int = 1920) -> Image.Image:
    w, h = img.size
    tw = int(round(h * out_w / out_h))
    if tw <= w:
        x0 = (w - tw) // 2
        img = img.crop((x0, 0, x0 + tw, h))
    else:
        th = int(round(w * out_h / out_w))
        y0 = (h - th) // 2
        img = img.crop((0, y0, w, y0 + th))
    return img.resize((out_w, out_h), Image.Resampling.LANCZOS)


def apply_post(img: Image.Image, t: float, post_events: list[dict]) -> Image.Image:
    for ev in post_events:
        s, e = ev["from"], ev["to"]
        if s <= t <= e:
            kind = ev.get("kind", "flash")
            u = (t - s) / max(1e-4, e - s)
            if kind == "flash":
                alpha = max(0.0, 1.0 - u) * ev.get("strength", 0.65)
                col = tuple(ev.get("color", [255, 255, 255]))
                overlay = Image.new("RGB", img.size, col)
                img = Image.blend(img, overlay, alpha)
            elif kind == "tint":
                col = tuple(ev.get("color", [255, 90, 90]))
                img = Image.blend(img, Image.new("RGB", img.size, col), ev.get("strength", 0.25))
            elif kind == "pan":
                # One short shutter within each shot. Captions stay sharp.
                radius = round(ev.get("radius", 12)*max(0., 1-abs(2*u-1))**1.4)
                if radius:
                    w, h = img.size
                    dy = round(radius*h/w)
                    wide = img.resize((w+2*radius,h+2*dy),Image.Resampling.BICUBIC)
                    total = 0
                    for offset in range(-4, 5):
                        x = radius+round(offset*radius/4)
                        sample = wide.crop((x,dy,x+w,dy+h))
                        weight = 5-abs(offset)
                        total += weight
                        img = Image.blend(img, sample, weight/total)
    return img


def assemble(story_dir: Path, out_rel: str, t0: float = 0.0, t1: float | None = None,
             fps: int = 30, captions: bool = True) -> Path:
    ff = find_ffmpeg()
    frames_dir = story_dir / "frames"
    words_all = json.loads((story_dir / "words.json").read_text(encoding="utf-8"))
    if t1 is None:
        t1 = float(words_all[-1]["e"]) + 0.35

    plan_path = story_dir / "plan.resolved.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() else {}
    post_events = plan.get("post", [])
    gamma = float(plan.get("gamma", 1))
    color = float(plan.get("color", 1))
    caption_y = float(plan.get("caption_y", .755))
    curve = [round(255 * (x / 255) ** (1 / gamma)) for x in range(256)] * 3

    i0 = max(0, int(round(t0 * fps)))
    i1 = int(round(t1 * fps))
    if i1 <= i0:
        raise ValueError("Empty frame range")
    missing = [i for i in range(i0, i1) if not (frames_dir / f"{i:05d}.jpg").is_file()]
    if missing:
        raise FileNotFoundError(f"Recapture {len(missing)} missing frames. First indices {missing[:10]}")
    sliced_words = [w for w in words_all if w["e"] >= t0 and w["s"] <= t1]
    chunks = chunk_words(sliced_words, max_words=3)
    font = load_font(74)

    out_path = story_dir / out_rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_video = out_path.with_suffix(".raw.mp4")

    # Build the full soundtrack once, then seek to the same timecode as the frames.
    mixer = Path(__file__).with_name("mix_audio.py")
    subprocess.run([sys.executable, str(mixer), str(story_dir), "--reuse"], check=True)
    mix_path = story_dir / "out/audio/mix.wav"
    duration = (i1-i0)/fps
    fade = min(.085, duration/3)
    cmd = [
        ff, "-y", "-v", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps), "-i", "-",
        "-ss", f"{i0/fps:.6f}", "-i", str(mix_path),
        "-af", f"apad,atrim=duration={duration:.6f},afade=t=out:st={duration-fade:.6f}:d={fade:.6f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "224k", "-ar", "48000",
        "-movflags", "+faststart", str(tmp_video),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for i in range(i0, i1):
        fp = frames_dir / f"{i:05d}.jpg"
        im = Image.open(fp).convert("RGB")
        if gamma != 1:
            im = im.point(curve)
        if color != 1:
            im = ImageEnhance.Color(im).enhance(color)
        im = crop_scale_916(im)
        t = i / fps
        if post_events:
            im = apply_post(im, t, post_events)
        if captions:
            draw_caption(im, t, chunks, font, caption_y)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed (code {rc})")

    tmp_video.replace(out_path)

    # Compact phone preview copy
    phone_path = out_path.with_name(out_path.stem + "_phone.mp4")
    subprocess.check_call([
        ff, "-y", "-v", "warning", "-i", str(out_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-pix_fmt", "yuv420p",
        "-c:a", "copy", str(phone_path),
    ])
    print(f"Assembled {out_path} ({out_path.stat().st_size / 1e6:.1f} MB) | frames={i1-i0}, missing=0")
    print(f"Phone copy: {phone_path} ({phone_path.stat().st_size / 1e6:.1f} MB)")
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("--out", default="out/video.mp4")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--no-captions", action="store_true")
    args = ap.parse_args()
    assemble(Path(args.story_dir), args.out, args.t0, args.t1, args.fps, captions=not args.no_captions)
