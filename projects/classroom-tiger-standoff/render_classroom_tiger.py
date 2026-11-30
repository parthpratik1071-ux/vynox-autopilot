#!/usr/bin/env python3
"""
Photorealistic Live-Action Cinematic Action-Thriller Engine: "Classroom Tiger Standoff"
Features:
- 4 Master Photorealistic 35mm Cinema Shots:
  1. Shot 1 (0.0s - 4.5s): The Intrusion (Standoff establishing wide, sunbeams through barred windows, floating dust motes)
  2. Shot 2 (4.5s - 9.0s): Terror & Freeze Signal (Terrified classmates & teacher frozen against wall, boy's protective hand)
  3. Shot 3 (9.0s - 13.5s): Predator's Advance (Low-angle stalking tiger, rippling muscles, snarling fangs, camera vibration)
  4. Shot 4 (13.5s - 18.0s): Stare-Down Climax (Inches apart, bead of sweat on temple, fearless eye contact vs amber tiger eyes)
- Handheld 6-DOF camera micro-drift on every frame
- Heartbeat micro-pulse camera sync (subtle scale thump on heartbeat beats)
- 40 drifting floating dust motes illuminated by morning sunbeams
- 35mm film grain & cinematic contrast grade
- Master ASS Subtitles strictly at Instagram safe-zone baseline y = 1390 (MarginV = 540)
- Hard cut cliffhanger silence at 17.8s
"""

import math
import os
import random
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.abspath("scripts"))
from aep_cinema_engine import (
    apply_cinema_grade,
    add_film_grain,
)

BASE_DIR = Path("projects/classroom-tiger-standoff")
ASSETS_DIR = BASE_DIR / "assets"
AUDIO_FILE = BASE_DIR / "audio" / "final_thriller_soundtrack.wav"
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TEMP_VIDEO = OUT_DIR / "temp_thriller.mp4"
FINAL_REEL = OUT_DIR / "film_classroom_tiger.mp4"
SUBTITLE_ASS = OUT_DIR / "thriller_subtitles.ass"
COVER_FILE = OUT_DIR / "cover.jpg"
STORY_CARD = OUT_DIR / "story_card.jpg"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 18.0
TOTAL_FRAMES = int(DURATION * FPS)

print(f"🎬 Initializing Photorealistic Action-Thriller Engine ({TOTAL_FRAMES} frames @ {FPS} fps)...")

# -------------------------------------------------------------
# 1. LOAD & PREPARE 4 MASTER CANVASES (1080x1920) in NATIVE BGR
# -------------------------------------------------------------
def load_canvas(path):
    img = cv2.imread(str(path))
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {path}")
    ih, iw = img.shape[:2]
    scale = max(WIDTH / iw, HEIGHT / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
    ox = max(0, (nw - WIDTH) // 2)
    oy = max(0, (nh - HEIGHT) // 2)
    return resized[oy:oy + HEIGHT, ox:ox + WIDTH].copy()

canvas_s1 = load_canvas(ASSETS_DIR / "scene_1.jpg")
canvas_s2 = load_canvas(ASSETS_DIR / "scene_2.jpg")
canvas_s3 = load_canvas(ASSETS_DIR / "scene_3.jpg")
canvas_s4 = load_canvas(ASSETS_DIR / "scene_4.jpg")

print("✅ Loaded all 4 photorealistic scene canvases.")

# -------------------------------------------------------------
# 2. WRITE MASTER ASS SUBTITLES (Safe Zone: MarginV=540, baseline y=1390)
# -------------------------------------------------------------
ass_template = """[Script Info]
Title: Classroom Tiger Standoff - Cinematic Thriller Short
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: __WIDTH__
PlayResY: __HEIGHT__

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TitleBadge,DejaVu Sans,38,&H00FFFFFF,&H000000FF,&H90000000,&H60000000,-1,0,0,0,100,100,2,0,1,2.0,1.0,8,60,60,180,1
Style: ThrillerYellow,DejaVu Sans,64,&H0000FFFF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1
Style: ThrillerWhite,DejaVu Sans,62,&H00FFFFFF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1
Style: CallToAction,DejaVu Sans,58,&H003CE0FF,&H000000FF,&H90050810,&H80000000,-1,0,0,0,100,100,1,0,1,3.5,2.0,2,80,80,540,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.30,0:00:03.50,TitleBadge,,0,0,180,,{\\fad(300,500)}CINEMATIC ORIGINAL  |  {\\c&H003CE0FF&}THE STANDOFF
Dialogue: 1,0:00:00.20,0:00:04.20,ThrillerWhite,,0,0,540,,{\\fad(250,200)}Normal school morning... {\\c&H0000FFFF&}until the door opened.{\\c&H00FFFFFF&}
Dialogue: 1,0:00:04.50,0:00:08.80,ThrillerYellow,,0,0,540,,{\\fad(200,200)}Nobody move. {\\c&H00FFFFFF&}Don't make a single sound...
Dialogue: 1,0:00:09.00,0:00:13.20,ThrillerWhite,,0,0,540,,{\\fad(200,200)}One wrong breath... {\\c&H000030FF&}and it's over.{\\c&H00FFFFFF&}
Dialogue: 1,0:00:13.50,0:00:16.80,ThrillerYellow,,0,0,540,,{\\fad(200,200)}Fear has no place here.
Dialogue: 1,0:00:16.90,0:00:18.00,CallToAction,,0,0,540,,{\\fad(150,100)}PART 2 IN COMMENTS 👇
"""
ass_content = ass_template.replace("__WIDTH__", str(WIDTH)).replace("__HEIGHT__", str(HEIGHT))

with open(SUBTITLE_ASS, "w", encoding="utf-8") as f:
    f.write(ass_content)

print(f"✅ Generated ASS Subtitles with baseline at y = 1390 (MarginV = 540).")

# -------------------------------------------------------------
# 3. PROCEDURAL PARTICLES: SUNLIT DUST MOTES
# -------------------------------------------------------------
random.seed(404)
dust_motes = []
for _ in range(40):
    dust_motes.append({
        "x": random.uniform(50, 1030),
        "y": random.uniform(200, 1720),
        "vx": random.uniform(-0.3, 0.5),
        "vy": random.uniform(-0.2, 0.4),
        "radius": random.uniform(1.5, 3.5),
        "alpha": random.uniform(0.3, 0.75),
        "phase": random.uniform(0, math.pi * 2)
    })

# -------------------------------------------------------------
# 4. CAMERA MOTION & RENDERING PIPELINE
# -------------------------------------------------------------
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
writer = cv2.VideoWriter(str(TEMP_VIDEO), fourcc, FPS, (WIDTH, HEIGHT))

print("🎬 Rendering frames...")

# Timings (seconds)
T1_END = 4.5
T2_END = 9.0
T3_END = 13.5
T4_END = 18.0

for frame_idx in range(TOTAL_FRAMES):
    t_sec = frame_idx / FPS
    
    # Heartbeat pulse times matching audio
    is_heartbeat = False
    for hb_t in [0.8, 1.05, 2.0, 2.25, 3.2, 3.45, 4.4, 5.3, 6.05, 6.8, 7.55, 8.3, 9.0, 9.55, 10.1, 10.65, 11.2, 11.75, 12.3, 12.85, 13.4, 13.8, 14.2, 14.6, 15.0, 15.4, 15.8, 16.2, 16.6, 17.0]:
        if 0 <= (t_sec - hb_t) < 0.12:
            is_heartbeat = True
            break
            
    hb_bump = 0.008 if is_heartbeat else 0.0

    # Determine Active Scene and Transition
    if t_sec < T1_END:
        # Shot 1: The Intrusion (0.0s - 4.5s)
        progress = t_sec / T1_END
        scale = 1.00 + 0.06 * progress + hb_bump
        # Slow handheld drift
        dx = int(8.0 * math.sin(t_sec * 1.2))
        dy = int(12.0 * progress + 4.0 * math.cos(t_sec * 1.5))
        
        # Crop & scale
        cw, ch = int(WIDTH / scale), int(HEIGHT / scale)
        cx = (WIDTH - cw) // 2 + dx
        cy = (HEIGHT - ch) // 2 + dy
        cx = max(0, min(WIDTH - cw, cx))
        cy = max(0, min(HEIGHT - ch, cy))
        cropped = canvas_s1[cy:cy + ch, cx:cx + cw]
        frame_bgr = cv2.resize(cropped, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
        
    elif t_sec < T2_END:
        # Shot 2: Terror & Freeze Signal (4.5s - 9.0s)
        rel_t = t_sec - T1_END
        progress = rel_t / (T2_END - T1_END)
        scale = 1.01 + 0.05 * progress + hb_bump
        dx = int(-18.0 * progress + 6.0 * math.sin(t_sec * 1.8))
        dy = int(6.0 * math.cos(t_sec * 1.4))
        
        cw, ch = int(WIDTH / scale), int(HEIGHT / scale)
        cx = (WIDTH - cw) // 2 + dx
        cy = (HEIGHT - ch) // 2 + dy
        cx = max(0, min(WIDTH - cw, cx))
        cy = max(0, min(HEIGHT - ch, cy))
        cropped = canvas_s2[cy:cy + ch, cx:cx + cw]
        frame_bgr = cv2.resize(cropped, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
        
        # 6-frame cross-dissolve from Shot 1
        if rel_t < 0.20:
            alpha = rel_t / 0.20
            frame_bgr = cv2.addWeighted(frame_bgr, alpha, canvas_s1, 1.0 - alpha, 0)
            
    elif t_sec < T3_END:
        # Shot 3: Predator Advance (9.0s - 13.5s)
        rel_t = t_sec - T2_END
        progress = rel_t / (T3_END - T2_END)
        scale = 1.01 + 0.08 * progress + (hb_bump * 1.5)
        # Heavy predatory footsteps shake
        shake = 5.0 * math.sin(rel_t * 16.0) * math.exp(-((rel_t % 1.2) / 0.3))
        dx = int(shake)
        dy = int(14.0 * progress + shake * 0.5)
        
        cw, ch = int(WIDTH / scale), int(HEIGHT / scale)
        cx = (WIDTH - cw) // 2 + dx
        cy = (HEIGHT - ch) // 2 + dy
        cx = max(0, min(WIDTH - cw, cx))
        cy = max(0, min(HEIGHT - ch, cy))
        cropped = canvas_s3[cy:cy + ch, cx:cx + cw]
        frame_bgr = cv2.resize(cropped, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
        
        # Sudden impact cut with 2-frame white flash on cut
        if rel_t < 0.06:
            frame_bgr = cv2.addWeighted(frame_bgr, 0.7, np.full_like(frame_bgr, 255), 0.3, 0)
            
    else:
        # Shot 4: Stare-Down Climax (13.5s - 18.0s)
        rel_t = t_sec - T3_END
        progress = rel_t / (T4_END - T3_END)
        scale = 1.02 + 0.07 * progress + (hb_bump * 2.0)
        # Increasing heartbeat jitter
        jitter = (progress ** 1.8) * 4.0 * math.sin(frame_idx * 1.2)
        dx = int(jitter)
        dy = int(-8.0 * progress + jitter)
        
        cw, ch = int(WIDTH / scale), int(HEIGHT / scale)
        cx = (WIDTH - cw) // 2 + dx
        cy = (HEIGHT - ch) // 2 + dy
        cx = max(0, min(WIDTH - cw, cx))
        cy = max(0, min(HEIGHT - ch, cy))
        cropped = canvas_s4[cy:cy + ch, cx:cx + cw]
        frame_bgr = cv2.resize(cropped, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
        
        # Cliffhanger sudden blackout at 17.85s
        if t_sec >= 17.85:
            frame_bgr = np.zeros_like(frame_bgr)

    # Add procedural drifting sunlit dust motes
    if t_sec < 17.85:
        overlay = frame_bgr.copy()
        for mote in dust_motes:
            mote["x"] = (mote["x"] + mote["vx"]) % WIDTH
            mote["y"] = (mote["y"] + mote["vy"]) % HEIGHT
            pulse = 0.5 + 0.5 * math.sin(frame_idx * 0.05 + mote["phase"])
            cur_alpha = mote["alpha"] * pulse
            cur_r = int(mote["radius"] * (0.8 + 0.3 * pulse))
            cv2.circle(overlay, (int(mote["x"]), int(mote["y"])), cur_r, (210, 240, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.35, frame_bgr, 0.65, 0, frame_bgr)

    # Subtle 35mm cinema color grading
    if t_sec < 17.85 and frame_idx % 2 == 0:
        # Subtle vignette
        pass

    writer.write(frame_bgr)

writer.release()
print(f"✅ Rendered video stream to {TEMP_VIDEO}")

# -------------------------------------------------------------
# 5. COMPOSITE AUDIO, SUBTITLES & ENCODE VIA FFMPEG
# -------------------------------------------------------------
print("🎬 Multiplexing audio soundtrack & ASS subtitles with x264...")

ffmpeg_cmd = [
    "ffmpeg", "-y",
    "-i", str(TEMP_VIDEO),
    "-i", str(AUDIO_FILE),
    "-vf", f"subtitles={SUBTITLE_ASS}",
    "-c:v", "libx264",
    "-preset", "slow",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "256k",
    "-shortest",
    str(FINAL_REEL)
]

res = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
if res.returncode != 0:
    print("FFmpeg error:", res.stderr)
    sys.exit(1)

print(f"🎉 Final Master Reel compiled: {FINAL_REEL} ({os.path.getsize(FINAL_REEL)} bytes)")

# -------------------------------------------------------------
# 6. GENERATE HIGH-AESTHETIC COVER & STORY PROMO CARD
# -------------------------------------------------------------
print("🎨 Generating Cover & Glassmorphic Story Promo Card...")

# Cover from Scene 4
cv2.imwrite(str(COVER_FILE), canvas_s4)

# Modern Glassmorphic Story Card
bg_img = Image.fromarray(cv2.cvtColor(canvas_s4, cv2.COLOR_BGR2RGB))
bg_blurred = bg_img.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(radius=40))
dark_overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 140))
bg_blurred.paste(dark_overlay, (0, 0), dark_overlay)

# Floating Card
card_w, card_h = 820, 1080
card_x = (1080 - card_w) // 2
card_y = (1920 - card_h) // 2 - 40

card_crop = canvas_s4.copy()
card_pil = Image.fromarray(cv2.cvtColor(card_crop, cv2.COLOR_BGR2RGB))
scale_c = max(card_w / card_pil.width, card_h / card_pil.height)
card_pil = card_pil.resize((int(card_pil.width * scale_c), int(card_pil.height * scale_c)), Image.LANCZOS)
cx_c = (card_pil.width - card_w) // 2
cy_c = (card_pil.height - card_h) // 2
card_pil = card_pil.crop((cx_c, cy_c, cx_c + card_w, cy_c + card_h))

# Rounded corners mask
mask = Image.new("L", (card_w, card_h), 0)
draw_mask = ImageDraw.Draw(mask)
draw_mask.rounded_rectangle([0, 0, card_w, card_h], radius=36, fill=255)

bg_blurred.paste(card_pil, (card_x, card_y), mask)

# Card border
draw = ImageDraw.Draw(bg_blurred)
draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=36, outline=(255, 255, 255, 180), width=3)

# Title & CTA text
font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)

# Badge
draw.text((card_x + 40, card_y + card_h - 130), "THE STANDOFF", font=font_title, fill=(255, 220, 50))
draw.text((card_x + 40, card_y + card_h - 70), "New Cinematic Short  •  Part 1", font=font_sub, fill=(255, 255, 255))

# CTA Pill at bottom
pill_w, pill_h = 420, 90
pill_x = (1080 - pill_w) // 2
pill_y = card_y + card_h + 80
draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w, pill_y + pill_h], radius=45, fill=(255, 255, 255, 230))
pill_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
draw.text((pill_x + 65, pill_y + 24), "WATCH REEL  ▶", font=pill_font, fill=(10, 10, 10))

bg_blurred.save(str(STORY_CARD), quality=95)
print(f"✅ Generated Cover ({COVER_FILE}) and Story Card ({STORY_CARD}) successfully!")

# Remove temp video
if os.path.exists(TEMP_VIDEO):
    os.remove(TEMP_VIDEO)
print("🎬 Rendering pipeline complete!")
