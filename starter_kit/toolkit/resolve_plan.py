"""Resolve word anchors in a story plan to exact seconds using words.json,
print every resolved anchor alongside its sentence (to catch wrong occurrences),
and check basic plan hygiene rules.

Anchor syntax:
  "word#1"       -> start time of 1st occurrence of 'word'
  "word#2+0.15"  -> start time of 2nd occurrence + 0.15s
  "word#1@end"   -> end time of 1st occurrence
  "L4"           -> start time of script line 4
  "L4@end"       -> end time of script line 4
  "L4@end+0.1"   -> end time of script line 4 + 0.1s
  12.34          -> literal seconds
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", w.lower())


def build_index(words: list[dict], sentences: list[dict]):
    by_word: dict[str, list[dict]] = {}
    for w in words:
        key = norm(w["w"])
        if key:
            by_word.setdefault(key, []).append(w)
    by_line: dict[int, dict] = {int(s["line"]): s for s in sentences}
    return by_word, by_line


def resolve_time(val: Any, by_word: dict, by_line: dict, log: list[str]) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    if not isinstance(val, str):
        raise ValueError(f"Invalid time value: {val!r}")
    s = val.strip()
    m_line = re.fullmatch(r"L(\d+)(@end)?([+-]\d+(?:\.\d+)?)?", s)
    if m_line:
        ln = int(m_line.group(1))
        end = bool(m_line.group(2))
        off = float(m_line.group(3) or 0.0)
        entry = by_line[ln]
        t = (entry["e"] if end else entry["s"]) + off
        log.append(f"  {s:18s} -> {t:6.2f}s | L{ln}: {entry['text']}")
        return round(t, 4)
    m_word = re.fullmatch(r"([a-zA-Z0-9']+)#(\d+)(@end)?([+-]\d+(?:\.\d+)?)?", s)
    if m_word:
        word = norm(m_word.group(1))
        occ = int(m_word.group(2))
        end = bool(m_word.group(3))
        off = float(m_word.group(4) or 0.0)
        hits = by_word.get(word, [])
        if occ < 1 or occ > len(hits):
            raise KeyError(f"Anchor {s!r}: found {len(hits)} occurrences of '{word}'")
        w = hits[occ - 1]
        t = (w["e"] if end else w["s"]) + off
        ln = w.get("line")
        sent = by_line[ln]["text"] if ln in by_line else ""
        log.append(f"  {s:18s} -> {t:6.2f}s | L{ln}: {sent}")
        return round(t, 4)
    if s == "END":
        last = max(e["e"] for e in by_line.values())
        return round(float(last) + 0.35, 4)
    return float(s)


def resolve_obj(obj: Any, by_word: dict, by_line: dict, log: list[str]) -> Any:
    if isinstance(obj, dict):
        return {k: resolve_obj(v, by_word, by_line, log) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_obj(v, by_word, by_line, log) for v in obj]
    if isinstance(obj, str) and (
        re.fullmatch(r"L\d+(@end)?([+-]\d+(?:\.\d+)?)?", obj.strip())
        or re.fullmatch(r"[a-zA-Z0-9']+#\d+(@end)?([+-]\d+(?:\.\d+)?)?", obj.strip())
        or obj.strip() == "END"
    ):
        return resolve_time(obj, by_word, by_line, log)
    return obj


def check_plan(plan: dict) -> list[str]:
    warnings: list[str] = []
    cast_ids = set(plan.get("cast", {}).keys())
    shots = plan.get("shots", [])
    prev_size = None
    for i, sh in enumerate(shots):
        t0, t1 = sh.get("from", 0.0), sh.get("to", 0.0)
        dur = t1 - t0
        if not sh.get("why"):
            warnings.append(f"Shot {i} ({t0:.2f}-{t1:.2f}s) missing 'why'")
        if dur <= 0:
            warnings.append(f"Shot {i} has non-positive duration ({dur:.2f}s)")
        size = sh.get("size", "medium")
        if size in ("close", "mcu") and prev_size in ("close", "mcu"):
            warnings.append(f"Shot {i} ({t0:.2f}s): two close-ups in a row ({prev_size} -> {size})")
        prev_size = size
        subj = sh.get("subject")
        if subj and isinstance(subj, str) and subj in cast_ids:
            pass
        stations = sh.get("stations", [])
        if len(stations) <= 1 and dur > 3.2:
            warnings.append(f"Shot {i} ({t0:.2f}-{t1:.2f}s): static shot > 3.2s ({dur:.2f}s)")
        for key in ("subject", "look_at"):
            v = sh.get(key)
            if isinstance(v, str) and v not in cast_ids and not v.startswith("@") and " " not in v:
                if v not in plan.get("anchors", {}):
                    pass
    for b in plan.get("beats", []):
        cid = b.get("char")
        if cid and cid not in cast_ids:
            warnings.append(f"Beat references unknown char '{cid}'")
    return warnings


def resolve_story(story_dir: Path) -> Path:
    words = json.loads((story_dir / "words.json").read_text(encoding="utf-8"))
    sentences = json.loads((story_dir / "sentences.json").read_text(encoding="utf-8"))
    plan = json.loads((story_dir / "plan.json").read_text(encoding="utf-8"))
    by_word, by_line = build_index(words, sentences)
    log: list[str] = []
    resolved = resolve_obj(plan, by_word, by_line, log)
    out = story_dir / "plan.resolved.json"
    out.write_text(json.dumps(resolved, indent=2), encoding="utf-8")
    print(f"Resolved {len(log)} anchors -> {out}")
    for line in log[:80]:
        print(line)
    if len(log) > 80:
        print(f"  ... ({len(log) - 80} more)")
    warns = check_plan(resolved)
    if warns:
        print("\nPlan warnings:")
        for w in warns:
            print("  WARN:", w)
    else:
        print("\nPlan checks: OK")
    return out


if __name__ == "__main__":
    resolve_story(Path(sys.argv[1]))
