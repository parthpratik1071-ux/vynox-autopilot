#!/usr/bin/env python3
"""
Dual-3D Photorealistic Action-Thriller Renderer: "The Standoff"
Uses Engine A (Three.js WebGL 3D camera + volumetric 3D floating dust motes)
fused with Engine B (Depth Anything V2 ONNX Neural Z-Depth 3D Mesh + Multi-Layer Parallax).
"""

import os
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from engine3d.studio import render_vfx_scene

BASE_DIR = REPO_ROOT / "projects" / "classroom-tiger-standoff"
ASSETS_DIR = BASE_DIR / "assets"
AUDIO_FILE = BASE_DIR / "audio" / "final_thriller_soundtrack.wav"
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUBTITLE_ASS = OUT_DIR / "thriller_3d_subtitles.ass"
TEMP_CONCAT = OUT_DIR / "temp_dual3d_concat.mp4"
FINAL_REEL = OUT_DIR / "film_classroom_tiger_3d.mp4"
COVER_FILE = OUT_DIR / "cover_3d.jpg"
STORY_CARD = OUT_DIR / "story_card_3d.jpg"

WIDTH, HEIGHT, FPS = 1080, 1920, 30

# 1. Write ASS subtitles (Instagram Safe Zone y=1390 / MarginV=540)
ass_content = f"""[Script Info]
Title: The Standoff Dual-3D Edition
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {WIDTH}
PlayResY: {HEIGHT}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TitleBadge,DejaVu Sans,38,&H00FFFFFF,&H000000FF,&H90000000,&H60000000,-1,0,0,0,100,100,2,0,1,2.0,1.0,8,60,60,180,1
Style: ThrillerYellow,DejaVu Sans,64,&H0000FFFF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1
Style: ThrillerWhite,DejaVu Sans,62,&H00FFFFFF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1
Style: CallToAction,DejaVu Sans,58,&H003CE0FF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.30,0:00:03.50,TitleBadge,,0,0,180,,{{\\fad(300,500)}}3D CINEMA ORIGINAL  |  {{\\c&H003CE0FF&}}THE STANDOFF
Dialogue: 1,0:00:00.20,0:00:04.20,ThrillerWhite,,0,0,540,,{{\\fad(250,200)}}Normal school morning... {{\\c&H0000FFFF&}}until the door opened.{{\\c&H00FFFFFF&}}
Dialogue: 1,0:00:04.50,0:00:08.80,ThrillerYellow,,0,0,540,,{{\\fad(200,200)}}Nobody move. {{\\c&H00FFFFFF&}}Don't make a single sound...
Dialogue: 1,0:00:09.00,0:00:13.20,ThrillerWhite,,0,0,540,,{{\\fad(200,200)}}One wrong breath... {{\\c&H000030FF&}}and it's over.{{\\c&H00FFFFFF&}}
Dialogue: 1,0:00:13.50,0:00:16.80,ThrillerYellow,,0,0,540,,{{\\fad(200,200)}}Fear has no place here.
Dialogue: 1,0:00:16.90,0:00:18.00,CallToAction,,0,0,540,,{{\\fad(150,100)}}PART 2 IN COMMENTS
"""
SUBTITLE_ASS.write_text(ass_content, encoding="utf-8")

# 2. Render each of the 4 photorealistic shots through Dual-3D Studio (Engine A + B)
shots = [
    ("scene_1.jpg", "orbit_dolly", 4.5, 2.4, 0.72),
    ("scene_2.jpg", "truck_right", 4.5, 2.2, 0.65),
    ("scene_3.jpg", "dolly_push",  4.5, 2.6, 0.80),
    ("scene_4.jpg", "handheld_3d", 4.5, 2.0, 0.70),
]

shot_clips = []
for idx, (fname, cam_mode, dur, dscale, cam_strength) in enumerate(shots, start=1):
    clip_out = OUT_DIR / f"shot_{idx}_3d.mp4"
    print(f"\n🎬 Rendering Shot {idx}/4 via Dual-3D Engine ({fname}, {cam_mode})...")
    render_vfx_scene({
        "bg": f"projects/classroom-tiger-standoff/assets/{fname}",
        "depth": "auto",
        "duration": dur,
        "fps": FPS,
        "width": WIDTH,
        "height": HEIGHT,
        "cameraMode": cam_mode,
        "cameraStrength": cam_strength,
        "depthScale": dscale,
        "depthBias": -1.0,
        "particles": True,
        "particleCount": 140,
        "particleColor": 0xffe4aa,
        "particleSize": 0.065,
        "output": str(clip_out.relative_to(REPO_ROOT)),
    })
    shot_clips.append(clip_out)

# 3. Concatenate all 4 3D clips with smooth 0.18s crossfade / hard cut on climax
concat_list = OUT_DIR / "concat_3d.txt"
concat_list.write_text("\n".join(f"file '{c.resolve()}'" for c in shot_clips))

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
    str(TEMP_CONCAT)
], check=True)

# 4. Multiplex thriller soundtrack + ASS safe-zone subtitles
subprocess.run([
    "ffmpeg", "-y",
    "-i", str(TEMP_CONCAT),
    "-i", str(AUDIO_FILE),
    "-vf", f"subtitles={SUBTITLE_ASS}",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "256k",
    "-shortest",
    str(FINAL_REEL)
], check=True)

# 5. Copy cover & refresh story card
s4 = cv2.imread(str(ASSETS_DIR / "scene_4.jpg"))
ih, iw = s4.shape[:2]
sc = max(WIDTH / iw, HEIGHT / ih)
s4_rs = cv2.resize(s4, (int(iw * sc), int(ih * sc)), interpolation=cv2.INTER_LANCZOS4)
ox, oy = (s4_rs.shape[1] - WIDTH) // 2, (s4_rs.shape[0] - HEIGHT) // 2
cv2.imwrite(str(COVER_FILE), s4_rs[oy:oy + HEIGHT, ox:ox + WIDTH])

for c in shot_clips:
    if c.exists():
        c.unlink()
for tmp in (TEMP_CONCAT, concat_list):
    if tmp.exists():
        tmp.unlink()

print(f"\n🎉 Dual-3D Master Reel Ready: {FINAL_REEL} ({FINAL_REEL.stat().st_size} bytes)")
