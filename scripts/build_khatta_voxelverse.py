#!/usr/bin/env python3
"""
Builds VOXELVERSE v2 3D Lyric Reel: `Khatta Flow — Seedhe Maut ft. KR$NA`
  - Uses upgraded `voxelverse_cinema.py` v2 (focal breathing, low-angle drop tilt,
    staggered per-line kinetic cascade, traveling bass corridor waves)
  - Reuses watertight Sculta `.glb` architecture (`voxelverse_portal.glb`, `voxelverse_monolith.glb`)
  - 1080x1920 @ 24fps, 16.0s -> film_khatta-flow-voxelverse.mp4 + cover + story_card + queue JSON
"""

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine3d"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import dual_engine_lyric_generator as delg  # noqa: E402
import reels_booster  # noqa: E402
import voxelverse_cinema  # noqa: E402

PROJ_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "khatta-flow-voxelverse"
AUDIO_WAV = PROJ_DIR / "audio" / "clip_raw.wav"
MASTER_WAV = PROJ_DIR / "audio" / "master.wav"
PORTAL_GLB = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "4am-voxelverse" / "sculta_assets" / "voxelverse_portal.glb"
MONO_GLB = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "4am-voxelverse" / "sculta_assets" / "voxelverse_monolith.glb"
BLEND_OUT = PROJ_DIR / "blender_assets" / "voxelverse_khatta.blend"
FRAMES_DIR = PROJ_DIR / "frames"
OUT_DIR = PROJ_DIR / "output"
OUT_MP4 = OUT_DIR / "film_khatta-flow-voxelverse.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"
QUEUE_JSON = REPO_ROOT / "projects" / "queue" / "2026-12-16_01_khatta_flow_voxelverse.json"

FPS = 24
DURATION = 16.0

LYRIC_INSTALLATIONS = [
    {
        "start": 0.40, "end": 2.00,
        "pos": (0.0, 1.85, 0.68),
        "line1": "GAZIPUR KA KHATTA", "line2": "MERI PEHCHAAN",
        "line1_z": 0.18, "line2_z": 0.0,
        "size1": 0.092, "size2": 0.118, "italic_top": True, "accent_gold": False,
    },
    {
        "start": 2.05, "end": 3.80,
        "pos": (0.0, 4.85, 0.70),
        "line1": "PEHCHAAN MUJHE", "line2": "SHER KHAN",
        "line1_z": 0.18, "line2_z": 0.0,
        "size1": 0.095, "size2": 0.135, "italic_top": True, "accent_gold": True,
    },
    {
        "start": 3.85, "end": 6.75,
        "pos": (0.0, 9.20, 0.72),
        "line1": "ZEHER KAAM KARU", "line2": "NA LE EHSAAN",
        "line1_z": 0.18, "line2_z": 0.0,
        "size1": 0.098, "size2": 0.132, "italic_top": True, "accent_gold": False,
    },
    {
        "start": 6.80, "end": 8.40,
        "pos": (0.0, 13.80, 0.76),
        "line1": "KING SIZED", "line2": "DOUBLE BED", "line3": "EAST SIDE TROUBLE",
        "line1_z": 0.22, "line2_z": 0.04, "line3_z": -0.14,
        "size1": 0.105, "size2": 0.138, "size3": 0.115,
        "italic_top": True, "accent_gold": True, "accent_gold_3": True, "heavy": True,
    },
    {
        "start": 8.45, "end": 11.80,
        "pos": (0.0, 18.60, 0.82),
        "line1": "BASS AUR TREBLE HAI", "line2": "HATIYAR FL HAI",
        "line1_z": 0.19, "line2_z": 0.0,
        "size1": 0.105, "size2": 0.142, "italic_top": False, "accent_gold": True, "heavy": True,
    },
    {
        "start": 11.85, "end": 16.00,
        "pos": (0.0, 24.40, 0.90),
        "line1": "FEEL LIKE KAIF", "line2": "TERI FIELDING GALAT HAI",
        "line1_z": 0.19, "line2_z": 0.0,
        "size1": 0.110, "size2": 0.128, "italic_top": False, "accent_gold": True, "heavy": True,
    },
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fft = voxelverse_cinema.extract_fft_curves(AUDIO_WAV, fps=FPS, duration=DURATION)

    sfx_cues = [
        {"t": 6.80, "type": "sub_swell", "dur": 0.60, "gain_db": -18},
        {"t": 11.85, "type": "kick_impact", "gain_db": -16},
    ]
    delg.build_weighted_audio(AUDIO_WAV, MASTER_WAV, sfx_cues)

    cfg = {
        "fps": FPS,
        "duration": DURATION,
        "width": 1080,
        "height": 1920,
        "samples": 6,
        "portal_glb": str(PORTAL_GLB.resolve()),
        "monolith_glb": str(MONO_GLB.resolve()),
        "blend_out": str(BLEND_OUT.resolve()),
        "frames_dir": str(FRAMES_DIR.resolve()),
        "font_bold": str((REPO_ROOT / "assets/fonts/Poppins-Bold.ttf").resolve()),
        "font_italic": str((REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf").resolve()),
        "lyrics": LYRIC_INSTALLATIONS,
        "fft": fft,
        "frame_start": 204,
    }
    voxelverse_cinema.run_voxelverse_blender(cfg)

    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%04d.png"),
        "-i", str(MASTER_WAV),
        "-vf", "noise=alls=2:allf=t,fade=t=in:st=0:d=0.25,fade=t=out:st=15.55:d=0.45",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "16M", "-bufsize", "32M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ], check=True)

    c_src = FRAMES_DIR / "frame_0240.png"
    if c_src.exists():
        Image.open(c_src).convert("RGB").save(COVER_JPG, quality=94)
        reels_booster.generate_story_card(
            cover_path=COVER_JPG,
            title="Khatta Flow",
            out_path=OUT_DIR / "story_card.jpg",
            handle="@vynox.lyrics",
            artist="Seedhe Maut • KR$NA",
            lyric="Bass aur treble hai, hatiyar FL hai...",
        )

    queue_data = {
        "title": "Khatta Flow — Seedhe Maut • KR$NA | VOXELVERSE v2 3D",
        "slot_type": "ai_3d_voxelverse",
        "render_style": "3d_voxelverse_v2",
        "song_title": "Khatta Flow",
        "artist": "Seedhe Maut • KR$NA",
        "video_path": "projects/series-dhh-lyric-videos/khatta-flow-voxelverse/output/film_khatta-flow-voxelverse.mp4",
        "cover_path": "projects/series-dhh-lyric-videos/khatta-flow-voxelverse/output/cover.jpg",
        "duration": 16.0,
        "caption": (
            "Gazipur ka khatta meri pehchaan... Bass aur treble hai, hatiyar FL hai. 🌑⚡\n\n"
            "Comment WALLPAPER to get the 4K VOXELVERSE v2 frame in your DM 📲🔥\n"
            "Seedhe Maut or KR$NA — whose verse hit harder? 👇\n\n"
            "Visuals: @vynox.lyrics • Khatta Flow — Seedhe Maut ft. KR$NA\n"
            "#khattaflow #seedhemaut #krsna #desihiphop #dhh #voxelverse #3dlyrics #lyricreels #reelsindia"
        ),
        "first_lyric": "gazipur ka khatta meri pehchaan",
    }
    QUEUE_JSON.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(OUT_MP4)],
        text=True,
    ))
    print(f"VOXELVERSE V2 PASS: {OUT_MP4} | {probe['streams'][0]['width']}x{probe['streams'][0]['height']} | "
          f"dur={float(probe['format']['duration']):.2f}s | size={OUT_MP4.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
