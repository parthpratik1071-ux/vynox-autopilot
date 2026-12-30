#!/usr/bin/env python3
"""
Builds 3D Voxel / Minecraft-Style Lyric Reel: `Mere Sapno Ki Rani — Kishore Kumar`
"""

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine3d"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import reels_booster  # noqa: E402
import voxel_minecraft_cinema  # noqa: E402
import voxelverse_cinema  # noqa: E402

PROJ_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "mere-sapno-ki-rani-voxel"
AUDIO_WAV = PROJ_DIR / "audio" / "clip_raw.wav"
FRAMES_DIR = PROJ_DIR / "frames"
OUT_DIR = PROJ_DIR / "output"
OUT_MP4 = OUT_DIR / "film_mere-sapno-ki-rani-voxel.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"
STORY_JPG = OUT_DIR / "story_card.jpg"
QUEUE_JSON = REPO_ROOT / "projects" / "queue" / "2026-12-28_01_mere_sapno_ki_rani_voxel.json"

FPS = 24
DURATION = 16.0

LYRICS = [
    {"start": 0.40, "end": 4.20, "pos": (0.0, 4.0, 3.0), "line1": "MERE SAPNO KI RANI", "line2": "KAB AAYEGI TU"},
    {"start": 4.25, "end": 8.20, "pos": (0.0, 4.0, 3.0), "line1": "AAYI RUT MASTAANI", "line2": "KAB AAYEGI TU"},
    {"start": 8.25, "end": 11.90, "pos": (0.0, 4.0, 3.0), "line1": "BEETI JAAYE ZINDAGAANI", "line2": "KAB AAYEGI TU"},
    {"start": 11.95, "end": 16.00, "pos": (0.0, 4.0, 3.0), "line1": "CHALI AA", "line2": "TU CHALI AA"},
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fft = voxelverse_cinema.extract_fft_curves(AUDIO_WAV, fps=FPS, duration=DURATION)
    cfg = {
        "fps": FPS,
        "duration": DURATION,
        "width": 1080,
        "height": 1920,
        "samples": 6,
        "frames_dir": str(FRAMES_DIR.resolve()),
        "tex_dir": str((REPO_ROOT / "assets/voxel_textures").resolve()),
        "font_bold": str((REPO_ROOT / "assets/fonts/Poppins-Bold.ttf").resolve()),
        "font_italic": str((REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf").resolve()),
        "lyrics": LYRICS,
        "fft": fft,
    }
    voxel_minecraft_cinema.run_voxel_blender(cfg)

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%04d.png"),
        "-i", str(AUDIO_WAV),
        "-vf", "fade=t=in:st=0:d=0.25,fade=t=out:st=15.55:d=0.45",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=out:st=15.55:d=0.45",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(OUT_MP4), "-f", "null", "-"], check=True)

    c_src = FRAMES_DIR / "frame_0140.png"
    if c_src.exists():
        Image.open(c_src).convert("RGB").save(COVER_JPG, quality=94)
        reels_booster.generate_story_card(
            cover_path=COVER_JPG,
            title="Mere Sapno Ki Rani",
            out_path=STORY_JPG,
            handle="@vynox.lyrics",
            artist="Kishore Kumar • 3D Voxel",
            lyric="Mere sapno ki rani, kab aayegi tu...",
        )

    queue_data = {
        "title": "Mere Sapno Ki Rani — Kishore Kumar | 3D Voxel Minecraft Reel",
        "slot_type": "ai_3d_lyric",
        "render_style": "3d_voxel_minecraft",
        "song_title": "Mere Sapno Ki Rani",
        "artist": "Kishore Kumar • Aradhana",
        "video_path": "projects/series-dhh-lyric-videos/mere-sapno-ki-rani-voxel/output/film_mere-sapno-ki-rani-voxel.mp4",
        "cover_path": "projects/series-dhh-lyric-videos/mere-sapno-ki-rani-voxel/output/cover.jpg",
        "duration": DURATION,
        "caption": (
            "Mere sapno ki rani... but in 3D Voxel Animation. 🚂❤️\n\n"
            "Comment PROMPT to get the Blender + 3D Voxel workflow in your DM 👇🔥\n"
            "Tag your Sapno Ki Rani! 🫶✨\n\n"
            "Visuals: @vynox.lyrics • Mere Sapno Ki Rani — Kishore Kumar\n"
            "#meresapnokirani #minecraft #voxelart #3danimation #oldhindisongs #lyricreels #reelsindia"
        ),
        "first_lyric": "mere sapno ki rani",
    }
    QUEUE_JSON.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(OUT_MP4)],
        text=True,
    ))
    print(f"VOXEL MC PASS: {OUT_MP4} | {probe['streams'][0]['width']}x{probe['streams'][0]['height']} | "
          f"dur={float(probe['format']['duration']):.2f}s | size={OUT_MP4.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
