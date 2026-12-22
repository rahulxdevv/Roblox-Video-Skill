"""Generate lively local TTS narration with kokoro-onnx and align word timestamps
with faster-whisper (audio decoded via ffmpeg so PyAV quirks never break it).

Usage:
    python make_voice.py <story_dir> [--voice am_puck] [--speed 1.12]
Outputs:
    <story_dir>/voice.wav
    <story_dir>/words.json   ([{"w": ..., "s": ..., "e": ...}, ...])
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

MODEL_DIR = Path(__file__).resolve().parent / "models"
KOKORO_MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
KOKORO_VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"


def ensure_ffmpeg_on_path() -> str:
    import shutil
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    # Check WinGet fallback in case shell started before PATH update
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = list(Path(local, "Microsoft", "WinGet", "Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))
    if candidates:
        candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return str(candidates[0])
    raise FileNotFoundError("ffmpeg not found on PATH or WinGet packages.")


def download_if_missing(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1_000_000:
        return dest
    print(f"Downloading {dest.name} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    print(f"Saved {dest} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def trim_long_pauses(samples: np.ndarray, sr: int, max_pause: float = 0.32, thresh: float = 0.012) -> np.ndarray:
    """Shorten inter-sentence silence so pacing feels lively and never drags."""
    win = int(sr * 0.02)
    n_wins = len(samples) // win
    if n_wins < 2:
        return samples
    rms = np.sqrt(np.mean(samples[: n_wins * win].reshape(n_wins, win) ** 2, axis=1))
    silent = rms < thresh
    keep = np.ones(n_wins, dtype=bool)
    max_s = int(max_pause / 0.02)
    run = 0
    for i, s in enumerate(silent):
        if s:
            run += 1
            if run > max_s:
                keep[i] = False
        else:
            run = 0
    chunks = [samples[i * win : (i + 1) * win] for i in range(n_wins) if keep[i]]
    out = np.concatenate(chunks) if chunks else samples
    # Add tiny clean head/tail padding
    pad = np.zeros(int(sr * 0.06), dtype=out.dtype)
    return np.concatenate([pad, out, pad])


def decode_audio_ffmpeg(wav_path: Path, sr: int = 16000) -> np.ndarray:
    ff = ensure_ffmpeg_on_path()
    cmd = [
        ff, "-v", "error", "-i", str(wav_path),
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(sr), "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32)


def norm_token(w: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", w.lower())


def align_script_words(script_text: str, whisper_words: list[dict]) -> list[dict]:
    script_tokens = script_text.split()
    s_norm = [norm_token(t) for t in script_tokens]
    w_norm = [norm_token(x["w"]) for x in whisper_words]

    sm = difflib.SequenceMatcher(None, s_norm, w_norm, autojunk=False)
    aligned: list[dict | None] = [None] * len(script_tokens)
    matched = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                wx = whisper_words[j1 + k]
                aligned[i1 + k] = {"w": script_tokens[i1 + k], "s": float(wx["s"]), "e": float(wx["e"])}
                matched += 1
        elif tag == "replace" and (j2 - j1) > 0:
            t0 = float(whisper_words[j1]["s"])
            t1 = float(whisper_words[j2 - 1]["e"])
            n = i2 - i1
            dt = max(0.05, t1 - t0) / max(1, n)
            for k in range(n):
                aligned[i1 + k] = {"w": script_tokens[i1 + k], "s": t0 + k * dt, "e": t0 + (k + 1) * dt}

    # Interpolate any remaining unmatched script words cleanly
    total_end = float(whisper_words[-1]["e"]) if whisper_words else max(0.5, len(script_tokens) * 0.27)
    i = 0
    while i < len(aligned):
        if aligned[i] is not None:
            i += 1
            continue
        j = i
        while j < len(aligned) and aligned[j] is None:
            j += 1
        t0 = aligned[i - 1]["e"] if i > 0 and aligned[i - 1] else 0.0
        t1 = aligned[j]["s"] if j < len(aligned) and aligned[j] else total_end
        if t1 <= t0:
            t1 = t0 + 0.12 * (j - i)
        dt = (t1 - t0) / (j - i)
        for k in range(j - i):
            aligned[i + k] = {"w": script_tokens[i + k], "s": t0 + k * dt, "e": t0 + (k + 1) * dt}
        i = j

    out = [{"w": a["w"], "s": round(a["s"], 3), "e": round(max(a["s"] + 0.03, a["e"]), 3)} for a in aligned if a]
    match_pct = 100.0 * matched / max(1, len(script_tokens))
    print(f"Alignment match: {matched}/{len(script_tokens)} ({match_pct:.1f}%)")
    return out


def generate_voice(story_dir: Path, voice: str = "am_puck", speed: float = 1.12, whisper_size: str = "base.en") -> None:
    script_path = story_dir / "script.txt"
    lines = [ln.strip() for ln in script_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    full_text = " ".join(lines)

    model_path = download_if_missing(KOKORO_MODEL_URL, MODEL_DIR / "kokoro-v1.0.onnx")
    voices_path = download_if_missing(KOKORO_VOICES_URL, MODEL_DIR / "voices-v1.0.bin")

    from kokoro_onnx import Kokoro
    kokoro = Kokoro(str(model_path), str(voices_path))

    parts = []
    sr_out = 24000
    for idx, line in enumerate(lines):
        print(f"  TTS {idx+1}/{len(lines)}: {line[:60]}...")
        audio, sr = kokoro.create(line, voice=voice, speed=speed, lang="en-us")
        sr_out = sr
        parts.append(trim_long_pauses(np.asarray(audio, dtype=np.float32), sr, max_pause=0.22))
        parts.append(np.zeros(int(sr * 0.14), dtype=np.float32))

    full_audio = np.concatenate(parts)
    # Trim very long accidental silences
    full_audio = trim_long_pauses(full_audio, sr_out, max_pause=0.36)
    wav_path = story_dir / "voice.wav"
    sf.write(str(wav_path), full_audio, sr_out)
    dur = len(full_audio) / sr_out
    print(f"Wrote {wav_path} ({dur:.2f}s @ {sr_out} Hz)")

    print("Running faster-whisper alignment...")
    from faster_whisper import WhisperModel
    pcm = decode_audio_ffmpeg(wav_path, sr=16000)
    wm = WhisperModel(whisper_size, device="cpu", compute_type="int8")
    segments, _ = wm.transcribe(pcm, word_timestamps=True, language="en", vad_filter=False)
    w_words = []
    for seg in segments:
        for w in seg.words or []:
            w_words.append({"w": w.word.strip(), "s": float(w.start), "e": float(w.end)})

    aligned = align_script_words(full_text, w_words)
    # Assign line indices for easy planning/debugging
    li = 0
    cursor = 0
    for idx, line in enumerate(lines):
        n = len(line.split())
        for k in range(n):
            if cursor + k < len(aligned):
                aligned[cursor + k]["line"] = idx + 1
        cursor += n

    words_path = story_dir / "words.json"
    words_path.write_text(json.dumps(aligned, indent=2), encoding="utf-8")

    # Stats
    wps = len(aligned) / max(0.01, dur)
    max_gap = 0.0
    gap_at = ""
    for a, b in zip(aligned, aligned[1:]):
        gap = b["s"] - a["e"]
        if gap > max_gap:
            max_gap = gap
            gap_at = f"'{a['w']}' -> '{b['w']}' @ {a['e']:.2f}s"
    print(f"Words: {len(aligned)} | Duration: {dur:.2f}s | Speed: {wps:.2f} w/s | Longest pause: {max_gap:.2f}s ({gap_at})")

    # Save handy sentence index for planning
    sent_index = []
    cur = 0
    for idx, line in enumerate(lines):
        n = len(line.split())
        if cur < len(aligned):
            s0 = aligned[cur]["s"]
            e0 = aligned[min(len(aligned) - 1, cur + n - 1)]["e"]
            sent_index.append({"line": idx + 1, "s": s0, "e": e0, "text": line})
        cur += n
    (story_dir / "sentences.json").write_text(json.dumps(sent_index, indent=2), encoding="utf-8")
    print(f"Wrote {words_path} and {story_dir / 'sentences.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("--voice", default="am_puck")
    ap.add_argument("--speed", type=float, default=1.12)
    ap.add_argument("--whisper", default="base.en")
    args = ap.parse_args()
    generate_voice(Path(args.story_dir), args.voice, args.speed, args.whisper)
