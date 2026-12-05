#!/usr/bin/env python3
"""
Pre-flight & post-render QA gate (`check.py` inspired by @getkeyframes).
Verifies plan PASS before rendering and render PASS before queuing.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def check_plan() -> bool:
    spec_path = BASE_DIR / "spec.json"
    if not spec_path.exists():
        print("plan FAIL: missing spec.json")
        return False

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    dur = float(spec["duration"])

    # 1. Verify fonts & raw audio exist
    for key, rel in spec["typography"].items():
        p = BASE_DIR / rel
        if not p.exists() or p.stat().st_size < 10_000:
            print(f"plan FAIL: missing or tiny font {key} -> {p}")
            return False

    raw_wav = BASE_DIR / "audio" / "clip_raw.wav"
    if not raw_wav.exists() or raw_wav.stat().st_size < 100_000:
        print(f"plan FAIL: missing raw audio {raw_wav}")
        return False

    # 2. Verify scenes cover [0, duration] seamlessly with no gaps/overlaps
    scenes = spec["scenes"]
    if not scenes or scenes[0]["start"] != 0.0 or abs(scenes[-1]["end"] - dur) > 1e-6:
        print("plan FAIL: scenes do not cover full [0, duration] cleanly")
        return False
    for a, b in zip(scenes, scenes[1:]):
        if abs(a["end"] - b["start"]) > 1e-6:
            print(f"plan FAIL: scene gap/overlap between {a['id']} and {b['id']}")
            return False

    # 3. Verify lyric beats are monotonic, non-overlapping, and impact_t lies inside [start, end]
    beats = spec["lyric_beats"]
    for i, beat in enumerate(beats):
        s, e, it = beat["start"], beat["end"], beat["impact_t"]
        if not (0.0 <= s <= it < e <= dur):
            print(f"plan FAIL: invalid timing in beat {beat['id']} ({s}, {it}, {e})")
            return False
        if i > 0 and beats[i - 1]["end"] > s + 1e-6:
            print(f"plan FAIL: overlapping beats {beats[i-1]['id']} -> {beat['id']}")
            return False

    # 4. Verify non-linear motion easing parameters exist
    mp = spec["motion_physics"]
    if mp["arrive_ease"] == [0, 0, 1, 1] or mp["anticipation_sec"] <= 0:
        print("plan FAIL: linear motion or missing anticipation violates @getkeyframes rules")
        return False

    print(f"plan PASS ({len(scenes)} scenes, {len(beats)} lyric beats, {len(spec['sfx_cues'])} SFX cues, {dur:.1f}s)")
    return True


def check_render(video_path: Path) -> bool:
    if not video_path.exists():
        print(f"render FAIL: missing video {video_path}")
        return False

    spec = json.loads((BASE_DIR / "spec.json").read_text(encoding="utf-8"))
    expected_dur = float(spec["duration"])

    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
        "-of", "json",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)
    streams = {s["codec_type"]: s for s in info.get("streams", [])}
    if "video" not in streams or "audio" not in streams:
        print("render FAIL: missing video or audio stream")
        return False

    v = streams["video"]
    if v.get("width") != spec["width"] or v.get("height") != spec["height"]:
        print(f"render FAIL: wrong resolution {v.get('width')}x{v.get('height')}")
        return False

    actual_dur = float(info["format"]["duration"])
    if abs(actual_dur - expected_dur) > 0.35:
        print(f"render FAIL: duration drift expected={expected_dur} actual={actual_dur:.2f}")
        return False

    print(f"render PASS ({v['width']}x{v['height']}, dur={actual_dur:.2f}s, video+audio intact)")
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["plan", "render", "all"], default="plan")
    parser.add_argument("--video", default="output/film_downers_at_dusk.mp4")
    args = parser.parse_args()

    ok = True
    if args.stage in ("plan", "all"):
        ok = check_plan() and ok
    if args.stage in ("render", "all"):
        ok = check_render(BASE_DIR / args.video) and ok

    print("all clear" if ok else "qa blocked")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
