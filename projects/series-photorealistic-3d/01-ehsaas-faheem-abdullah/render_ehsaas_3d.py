#!/usr/bin/env python3
"""
Photorealistic 3D Monsoon Cinema Renderer: "Ehsaas" - Faheem Abdullah & Duha Shah
Uses Engine B (Depth Anything V2 ONNX Neural Z-Depth + Multi-Layer 3D Spatial Parallax & Bokeh)
+ Real-time Falling Monsoon Rain Streaks & Warm Golden Light Motes
+ Safe-Zone ASS Subtitles (y = 1390 / MarginV = 540)
"""

import math
import os
import random
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from engine3d.studio import render_parallax_clip

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
AUDIO_FILE = BASE_DIR / "audio" / "ehsaas_clip.wav"
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUBTITLE_ASS = OUT_DIR / "ehsaas_subtitles.ass"
TEMP_CONCAT = OUT_DIR / "temp_ehsaas_3d.mp4"
TEMP_RAIN = OUT_DIR / "temp_ehsaas_rain.mp4"
FINAL_REEL = OUT_DIR / "film_ehsaas_3d.mp4"
COVER_FILE = OUT_DIR / "cover.jpg"

WIDTH, HEIGHT, FPS = 1080, 1920, 30

# 1. ASS Subtitles strictly at Instagram Safe Zone y=1390 (MarginV=540)
ass_content = f"""[Script Info]
Title: Ehsaas - Photorealistic 3D Monsoon Cinema
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {WIDTH}
PlayResY: {HEIGHT}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TitleBadge,DejaVu Sans,36,&H00FFFFFF,&H000000FF,&H90000000,&H60000000,-1,0,0,0,100,100,2,0,1,2.0,1.0,8,60,60,180,1
Style: LyricGold,DejaVu Sans,60,&H00FFFFFF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.40,0:00:04.50,TitleBadge,,0,0,180,,{{\\fad(400,600)}}FAHEEM ABDULLAH  |  {{\\c&H003CE0FF&}}EHSAAS
Dialogue: 1,0:00:00.30,0:00:05.30,LyricGold,,0,0,540,,{{\\fad(250,200)}}Tere bina {{\\c&H003CE0FF&}}kuchh nahi hai{{\\c&H00FFFFFF&}} yeh dil...
Dialogue: 1,0:00:05.50,0:00:10.80,LyricGold,,0,0,540,,{{\\fad(200,200)}}Barishon mein bhi {{\\c&H00FFB040&}}tera ehsaas{{\\c&H00FFFFFF&}} hai...
Dialogue: 1,0:00:11.00,0:00:16.30,LyricGold,,0,0,540,,{{\\fad(200,200)}}Har boond mein {{\\c&H003CE0FF&}}chhupa hai naam tera{{\\c&H00FFFFFF&}}...
Dialogue: 1,0:00:16.50,0:00:21.60,LyricGold,,0,0,540,,{{\\fad(200,400)}}Mera har pal {{\\c&H0055EEFF&}}ab bas tera hai{{\\c&H00FFFFFF&}}...
"""
SUBTITLE_ASS.write_text(ass_content, encoding="utf-8")

# 2. Render 4 Neural 3D Depth-Parallax Shots via Engine B
shots = [
    ("scene_1.jpg", "dolly_in",    5.5, 0.45),
    ("scene_2.jpg", "orbit_dolly", 5.5, 0.50),
    ("scene_3.jpg", "orbit_left",  5.5, 0.50),
    ("scene_4.jpg", "handheld_3d", 5.5, 0.40),
]

shot_clips = []
for idx, (fname, mot, dur, bokeh) in enumerate(shots, start=1):
    out_clip = OUT_DIR / f"shot_{idx}.mp4"
    print(f"🎥 Rendering Shot {idx}/4 via Engine B Neural 3D Parallax ({fname}, {mot})...")
    render_parallax_clip(
        ASSETS_DIR / fname,
        out_clip,
        motion_type=mot,
        duration=dur,
        fps=FPS,
        bokeh_strength=bokeh,
    )
    shot_clips.append(out_clip)

concat_txt = OUT_DIR / "concat.txt"
concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in shot_clips))

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
    str(TEMP_CONCAT)
], check=True)

# 3. Add photorealistic angled monsoon rain streaks & golden lantern bokeh shimmer
cap = cv2.VideoCapture(str(TEMP_CONCAT))
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(str(TEMP_RAIN), fourcc, FPS, (WIDTH, HEIGHT))

random.seed(777)
raindrops = [{
    "x": random.uniform(0, WIDTH),
    "y": random.uniform(-HEIGHT, HEIGHT),
    "len": random.uniform(22, 48),
    "vy": random.uniform(34, 52),
    "vx": random.uniform(-4.5, -2.5),
    "alpha": random.uniform(0.18, 0.42),
} for _ in range(95)]

motes = [{
    "x": random.uniform(50, WIDTH - 50),
    "y": random.uniform(150, HEIGHT - 200),
    "r": random.uniform(2.0, 4.5),
    "vx": random.uniform(-0.3, 0.3),
    "vy": random.uniform(-0.4, 0.2),
    "phase": random.uniform(0, math.pi * 2),
} for _ in range(30)]

frame_idx = 0
while True:
    ret, frame = cap.read()
    if not ret:
        break
    overlay = frame.copy()
    for d in raindrops:
        d["x"] = (d["x"] + d["vx"]) % WIDTH
        d["y"] = (d["y"] + d["vy"])
        if d["y"] > HEIGHT + 50:
            d["y"] = random.uniform(-80, -10)
            d["x"] = random.uniform(0, WIDTH)
        x1, y1 = int(d["x"]), int(d["y"])
        x2, y2 = int(x1 + d["vx"] * 0.7), int(y1 + d["len"])
        cv2.line(overlay, (x1, y1), (x2, y2), (210, 225, 240), 1, cv2.LINE_AA)

    for m in motes:
        m["x"] = (m["x"] + m["vx"]) % WIDTH
        m["y"] = (m["y"] + m["vy"]) % HEIGHT
        pulse = 0.5 + 0.5 * math.sin(frame_idx * 0.08 + m["phase"])
        cv2.circle(overlay, (int(m["x"]), int(m["y"])), int(m["r"]), (140, 210, 255), -1, cv2.LINE_AA)

    blended = cv2.addWeighted(overlay, 0.28, frame, 0.72, 0)
    writer.write(blended)
    frame_idx += 1

cap.release()
writer.release()

# 4. Composite Audio & ASS Subtitles
subprocess.run([
    "ffmpeg", "-y",
    "-i", str(TEMP_RAIN),
    "-i", str(AUDIO_FILE),
    "-vf", f"subtitles={SUBTITLE_ASS}",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "256k",
    "-shortest",
    str(FINAL_REEL)
], check=True)

# Cover image from Scene 4
s4 = cv2.imread(str(ASSETS_DIR / "scene_4.jpg"))
ih, iw = s4.shape[:2]
sc = max(WIDTH / iw, HEIGHT / ih)
s4_rs = cv2.resize(s4, (int(iw * sc), int(ih * sc)), interpolation=cv2.INTER_LANCZOS4)
ox, oy = (s4_rs.shape[1] - WIDTH) // 2, (s4_rs.shape[0] - HEIGHT) // 2
cv2.imwrite(str(COVER_FILE), s4_rs[oy:oy + HEIGHT, ox:ox + WIDTH])

# Cleanup temp clips
for c in shot_clips:
    if c.exists():
        c.unlink()
for tmp in (TEMP_CONCAT, TEMP_RAIN, concat_txt):
    if tmp.exists():
        tmp.unlink()

print(f"🎉 Ehsaas Photorealistic 3D Monsoon Reel ready: {FINAL_REEL} ({FINAL_REEL.stat().st_size} bytes)")
