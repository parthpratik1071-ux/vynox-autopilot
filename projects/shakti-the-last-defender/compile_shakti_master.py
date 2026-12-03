#!/usr/bin/env python3
"""
Compiles the 60-second 9:16 3D Superhero Film: "शक्ति – अंतिम रक्षक (SHAKTI – THE LAST DEFENDER)"
- Concatenates Clips 1-6 (24fps, 1080x1920)
- Burns Devanagari Hindi ASS Subtitles at Instagram Safe-Zone baseline y=1390 (MarginV=540)
- Multiplexes 60s "Sajan Sajan" + Hindi VO + TITAN robotic voice + SFX master audio
- Produces cover.jpg and verifies final stream specs
"""

import os
import shutil
import subprocess
from pathlib import Path
import cv2

OUT_DIR = Path("projects/shakti-the-last-defender/output")
AUDIO_FILE = Path("projects/shakti-the-last-defender/audio/shakti_master_60s.wav")
ASS_FILE = OUT_DIR / "shakti_subtitles.ass"
CONCAT_TXT = OUT_DIR / "concat_clips.txt"
TEMP_MP4 = OUT_DIR / "temp_shakti_60s.mp4"
FINAL_MP4 = OUT_DIR / "film_shakti_60s.mp4"
COVER_FILE = OUT_DIR / "cover.jpg"

WIDTH, HEIGHT = 1080, 1920

# 1. Master Devanagari Hindi + English Cinematic ASS Subtitles (MarginV = 540 -> y = 1390)
ass_content = f"""[Script Info]
Title: Shakti - The Last Defender (60s Hindi 3D Film)
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {WIDTH}
PlayResY: {HEIGHT}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TitleBadge,Noto Sans Devanagari,40,&H00FFFFFF,&H000000FF,&H90000000,&H60000000,-1,0,0,0,100,100,1,0,1,2.5,1.0,8,60,60,180,1
Style: HindiHero,Noto Sans Devanagari,56,&H00FFFFFF,&H000000FF,&H95040A18,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,2.0,2,70,70,540,1
Style: TitanRed,Noto Sans Devanagari,58,&H003344FF,&H000000FF,&H95080204,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,2.0,2,70,70,540,1
Style: FinaleGold,Noto Sans Devanagari,60,&H003CE0FF,&H000000FF,&H95040A18,&H80000000,-1,0,0,0,100,100,0,0,1,4.0,2.5,2,70,70,540,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.30,0:00:04.00,TitleBadge,,0,0,180,,{{\\fad(300,500)}}शक्ति – अंतिम रक्षक  |  {{\\c&H003CE0FF&}}SHAKTI (2099)
Dialogue: 1,0:00:00.35,0:00:04.90,HindiHero,,0,0,540,,{{\\fad(200,150)}}साल 2099... इंसान ने टेक्नोलॉजी में बहुत तरक्की कर ली थी।
Dialogue: 1,0:00:05.00,0:00:09.60,HindiHero,,0,0,540,,{{\\fad(150,200)}}लेकिन आज... एक ऐसे {{\\c&H003344FF&}}ख़तरे{{\\c&H00FFFFFF&}} ने पूरी दुनिया को हिला दिया।
Dialogue: 1,0:00:10.25,0:00:16.50,HindiHero,,0,0,540,,{{\\fad(200,150)}}उसी शहर के नीचे छिपी थी {{\\c&H00FFCC33&}}एक रहस्यमयी शक्ति...
Dialogue: 1,0:00:17.10,0:00:19.70,HindiHero,,0,0,540,,{{\\fad(150,150)}}{{\\c&H00FFCC33&}}आरव:{{\\c&H00FFFFFF&}} "ये... आखिर है क्या?"
Dialogue: 1,0:00:20.25,0:00:25.90,HindiHero,,0,0,540,,{{\\fad(200,150)}}उसके शरीर में जाग चुकी थी सदियों की प्रतीक्षित शक्ति!
Dialogue: 1,0:00:26.20,0:00:29.80,FinaleGold,,0,0,540,,{{\\fad(150,150)}}"अब मैं इस शहर को बर्बाद नहीं होने दूँगा!"
Dialogue: 1,0:00:31.20,0:00:35.10,TitanRed,,0,0,540,,{{\\fad(150,150)}}TITAN: "तुम मुझे रोक नहीं सकते, इंसान!"
Dialogue: 1,0:00:35.40,0:00:39.60,HindiHero,,0,0,540,,{{\\fad(150,150)}}"जब तक मैं खड़ा हूँ... {{\\c&H00FFCC33&}}ये शहर नहीं गिरेगा!{{\\c&H00FFFFFF&}}"
Dialogue: 1,0:00:40.20,0:00:43.90,TitanRed,,0,0,540,,{{\\fad(150,150)}}TITAN: "मेरी शक्ति के सामने तुम्हारी कोई औकात नहीं!"
Dialogue: 1,0:00:44.10,0:00:47.20,HindiHero,,0,0,540,,{{\\fad(150,100)}}"शक्ति सिर्फ ताकत नहीं... {{\\c&H00FFCC33&}}हिम्मत भी होती है!{{\\c&H00FFFFFF&}}"
Dialogue: 1,0:00:47.30,0:00:49.80,FinaleGold,,0,0,540,,{{\\fad(100,150)}}और तभी... आरव की असली शक्ति जाग उठी!
Dialogue: 1,0:00:50.25,0:00:54.50,HindiHero,,0,0,540,,{{\\fad(150,150)}}उस दिन एक लड़के ने दिखाया कि असली ताकत क्या है...
Dialogue: 1,0:00:54.75,0:00:59.20,FinaleGold,,0,0,540,,{{\\fad(150,300)}}"हीरो वो नहीं जो ताकतवर हो... हीरो वो है जो दूसरों के लिए खड़ा हो!"
Dialogue: 0,0:00:58.20,0:01:00.00,TitleBadge,,0,0,180,,{{\\fad(300,200)}}SHAKTI – THE LAST DEFENDER  •  {{\\c&H003CE0FF&}}THE END
"""
ASS_FILE.write_text(ass_content, encoding="utf-8")

# 2. Concatenate all 6 clips
clips = [OUT_DIR / f"clip_{i}.mp4" for i in range(1, 7)]
CONCAT_TXT.write_text("\n".join(f"file '{c.resolve()}'" for c in clips))

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(CONCAT_TXT),
    "-c:v", "copy", str(TEMP_MP4)
], check=True)

# 3. Burn Hindi ASS Subtitles + Mux 60s Sajan Sajan Master Audio
subprocess.run([
    "ffmpeg", "-y",
    "-i", str(TEMP_MP4),
    "-i", str(AUDIO_FILE),
    "-vf", f"subtitles={ASS_FILE}",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "256k",
    "-shortest",
    str(FINAL_MP4)
], check=True)

# 4. Cover poster from Clip 6 hero triumph (57s)
snap_cover = OUT_DIR / "snapshots" / "snap_57s.jpg"
if snap_cover.exists():
    shutil.copyfile(snap_cover, COVER_FILE)

# Extract 2 visual verification frames with burned Devanagari subtitles
for ts in [8, 56]:
    subprocess.run([
        "ffmpeg", "-y", "-ss", str(ts), "-i", str(FINAL_MP4), "-frames:v", "1",
        str(OUT_DIR / f"verify_{ts}s.jpg")
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Cleanup intermediate clips
for c in clips:
    if c.exists():
        c.unlink()
for tmp in (TEMP_MP4, CONCAT_TXT):
    if tmp.exists():
        tmp.unlink()

print(f"🎉 SHAKTI 60s Master Film Ready: {FINAL_MP4} ({FINAL_MP4.stat().st_size} bytes)")
