"""Generate lively narration via ElevenLabs API, pick/match a youthful male storyteller
voice close to the reference (~190 Hz median F0), trim long pauses, and align exact word
timestamps with faster-whisper.

Usage:
    ELEVENLABS_API_KEY=... python make_voice_elevenlabs.py <story_dir> [--voice-name Liam] [--speed 1.12]
    Or pass --key-file <path> to read the key cleanly without echoing it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_voice import align_script_words, decode_audio_ffmpeg, ensure_ffmpeg_on_path, trim_long_pauses


def list_voices(api_key: str) -> list[dict]:
    r = requests.get(
        "https://api.elevenlabs.io/v1/voices",
        headers={"xi-api-key": api_key},
        timeout=20,
    )
    r.raise_for_status()
    return r.json().get("voices", [])


def pick_voice(voices: list[dict], preferred_name: str | None = None) -> dict:
    if preferred_name:
        for v in voices:
            if v.get("name", "").lower() == preferred_name.lower():
                return v
    # Prefer energetic young American male storyteller voices (closest to ~190 Hz reference)
    pref_order = ["liam", "charlie", "will", "josh", "harry", "chris", "eric", "river", "brian"]
    for want in pref_order:
        for v in voices:
            if v.get("name", "").lower().startswith(want):
                return v
    for v in voices:
        lbl = v.get("labels", {}) or {}
        if lbl.get("gender") == "male" and "young" in str(lbl.get("age", "")).lower():
            return v
    return voices[0]


def synthesize_line(api_key: str, voice_id: str, text: str, model_id: str, speed: float, out_mp3: Path) -> None:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.42,
            "similarity_boost": 0.78,
            "style": 0.35,
            "use_speaker_boost": True,
            "speed": speed,
        },
    }
    r = requests.post(
        url,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        json=payload,
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs TTS failed ({r.status_code}): {r.text[:300]}")
    out_mp3.write_bytes(r.content)


def estimate_f0(samples: np.ndarray, sr: int) -> float:
    win = int(sr * 0.04)
    f0s = []
    for i in range(0, len(samples) - win, win // 2):
        seg = samples[i : i + win]
        if np.sqrt(np.mean(seg ** 2)) < 0.04:
            continue
        seg = seg - seg.mean()
        ac = np.correlate(seg, seg, mode="full")[len(seg) - 1 :]
        lo, hi = int(sr / 340), int(sr / 80)
        p = lo + int(np.argmax(ac[lo:hi]))
        if ac[0] > 0 and ac[p] > 0.35 * ac[0]:
            f0s.append(sr / p)
    return float(np.median(f0s)) if f0s else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("--key-file", default=None)
    ap.add_argument("--voice-name", default=None)
    ap.add_argument("--voice-id", default=None)
    ap.add_argument("--model", default="eleven_multilingual_v2")
    ap.add_argument("--speed", type=float, default=1.14)
    ap.add_argument("--list-only", action="store_true")
    args = ap.parse_args()

    api_key = ""
    if args.key_file:
        api_key = Path(args.key_file).read_text(encoding="utf-8").strip()
    else:
        api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Missing ElevenLabs API key (--key-file or ELEVENLABS_API_KEY).")

    voices = list_voices(api_key)
    if args.list_only:
        for v in voices:
            lbl = v.get("labels", {}) or {}
            print(f"{v['voice_id']} | {v['name']} | {lbl}")
        return

    if args.voice_id:
        voice = {"voice_id": args.voice_id, "name": args.voice_id}
    else:
        voice = pick_voice(voices, args.voice_name)
    print(f"Selected ElevenLabs voice: {voice['name']} ({voice['voice_id']})")

    story_dir = Path(args.story_dir)
    lines = [ln.strip() for ln in (story_dir / "script.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
    full_text = " ".join(lines)

    # Generate the WHOLE script in one API call so prosody & pacing flow naturally
    raw_mp3 = story_dir / "voice_el_raw.mp3"
    synthesize_line(api_key, voice["voice_id"], full_text, args.model, args.speed, raw_mp3)

    # Decode to 24kHz mono WAV and trim excessive silence
    pcm = decode_audio_ffmpeg(raw_mp3, sr=24000)
    trimmed = trim_long_pauses(pcm, 24000, max_pause=0.34)
    wav_path = story_dir / "voice.wav"
    sf.write(str(wav_path), trimmed, 24000)
    dur = len(trimmed) / 24000.0
    f0 = estimate_f0(trimmed, 24000)
    print(f"Wrote {wav_path} ({dur:.2f}s @ 24000 Hz, median F0 ~{f0:.1f} Hz)")

    # Align word timestamps with faster-whisper
    from faster_whisper import WhisperModel
    pcm16 = decode_audio_ffmpeg(wav_path, sr=16000)
    wm = WhisperModel("base.en", device="cpu", compute_type="int8")
    segments, _ = wm.transcribe(pcm16, word_timestamps=True, language="en", vad_filter=False)
    w_words = [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for seg in segments for w in (seg.words or [])]
    aligned = align_script_words(full_text, w_words)

    cur = 0
    sent_index = []
    for idx, line in enumerate(lines):
        n = len(line.split())
        for k in range(n):
            if cur + k < len(aligned):
                aligned[cur + k]["line"] = idx + 1
        if cur < len(aligned):
            s0 = aligned[cur]["s"]
            e0 = aligned[min(len(aligned) - 1, cur + n - 1)]["e"]
            sent_index.append({"line": idx + 1, "s": s0, "e": e0, "text": line})
        cur += n

    (story_dir / "words.json").write_text(json.dumps(aligned, indent=2), encoding="utf-8")
    (story_dir / "sentences.json").write_text(json.dumps(sent_index, indent=2), encoding="utf-8")
    wps = len(aligned) / max(0.01, dur)
    max_gap = max((b["s"] - a["e"] for a, b in zip(aligned, aligned[1:])), default=0.0)
    print(f"Words: {len(aligned)} | Duration: {dur:.2f}s | Speed: {wps:.2f} w/s | Longest pause: {max_gap:.2f}s")


if __name__ == "__main__":
    main()
