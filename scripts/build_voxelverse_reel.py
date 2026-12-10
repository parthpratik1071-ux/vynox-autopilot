#!/usr/bin/env python3
"""
Builds the single VOXELVERSE Masterpiece Showcase Reel (`4AM in Karachi — Talha Anjum`):
  - Sculta architectural obsidian/chrome portal & sanctuary monolith `.glb`
  - Real 4-band FFT audio-reactive drivers extracted from `clip_raw.wav`
  - Continuous 3-chamber 3D world + beveled metallic 3D typography in Blender 4.2.23 LTS
  - 35mm fine film grain + master AAC mux -> 1080x1920 MP4 + cover + Story card
"""

import argparse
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

PROJ_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "4am-voxelverse"
AUDIO_WAV = PROJ_DIR / "audio" / "clip_raw.wav"
MASTER_WAV = PROJ_DIR / "audio" / "master.wav"
PORTAL_GLB = PROJ_DIR / "sculta_assets" / "voxelverse_portal.glb"
MONO_GLB = PROJ_DIR / "sculta_assets" / "voxelverse_monolith.glb"
BLEND_OUT = PROJ_DIR / "blender_assets" / "voxelverse_4am.blend"
FRAMES_DIR = PROJ_DIR / "frames"
OUT_DIR = PROJ_DIR / "output"
OUT_MP4 = OUT_DIR / "film_4am-voxelverse.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"

FPS = 24
DURATION = 16.0

# Placed sequentially along camera dolly trajectory (`y = -3.4 -> 24.2`, focus 3.45m ahead!)
# Keeps every lyric sculpture framed cleanly inside central 9:16 region.
LYRIC_INSTALLATIONS = [
    {
        "start": 0.65, "end": 3.20,
        "pos": (0.0, 2.35, 0.68),
        "line1": "BAAGH KO TU", "line2": "SHAAKH MAT DIKHA",
        "line1_z": 0.17, "line2_z": 0.0,
        "size1": 0.095, "size2": 0.116, "italic_top": True, "accent_gold": False,
    },
    {
        "start": 3.25, "end": 5.75,
        "pos": (0.0, 6.85, 0.70),
        "line1": "CHOTAY MUJHE", "line2": "AANKH MAT DIKHA",
        "line1_z": 0.17, "line2_z": 0.0,
        "size1": 0.095, "size2": 0.116, "italic_top": True, "accent_gold": False,
    },
    {
        "start": 5.75, "end": 8.40,
        "pos": (0.0, 12.20, 0.74),
        "line1": "TU ROSHNI MAT DAAL", "line2": "MERI ZAAT PE",
        "line1_z": 0.19, "line2_z": 0.0,
        "size1": 0.105, "size2": 0.155, "italic_top": True, "accent_gold": True,
    },
    {
        "start": 8.45, "end": 11.00,
        "pos": (0.0, 17.55, 0.78),
        "line1": "TU SURAJ KO", "line2": "CHIRAAGH MAT", "line3": "DIKHA",
        "line1_z": 0.22, "line2_z": 0.04, "line3_z": -0.14,
        "size1": 0.105, "size2": 0.142, "size3": 0.148,
        "italic_top": True, "accent_gold": True, "accent_gold_3": True, "heavy": True,
    },
    {
        "start": 11.05, "end": 13.50,
        "pos": (0.0, 21.85, 0.84),
        "line1": "HISAAB KAR CHUKA", "line2": "APNE AMAAL KA",
        "line1_z": 0.19, "line2_z": 0.0,
        "size1": 0.105, "size2": 0.148, "italic_top": False, "accent_gold": True, "heavy": True,
    },
    {
        "start": 13.55, "end": 16.00,
        "pos": (0.0, 24.90, 0.92),
        "line1": "BEHAD GUNAHGAR", "line2": "BEHAD KHATAKAR",
        "line1_z": 0.19, "line2_z": 0.0,
        "size1": 0.110, "size2": 0.145, "italic_top": False, "accent_gold": False, "heavy": True,
    },
]


def main():
    parser = argparse.ArgumentParser(description="VOXELVERSE 3D Music Video Builder")
    parser.add_argument("--samples-only", action="store_true", help="Render 3 diagnostic sample frames only")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fft = voxelverse_cinema.extract_fft_curves(AUDIO_WAV, fps=FPS, duration=DURATION)

    # Subtle sub-bass weight & crisp drop cue mixed cleanly under raw studio track
    sfx_cues = [
        {"t": 5.75, "type": "sub_swell", "dur": 0.65, "gain_db": -18},
        {"t": 11.00, "type": "kick_impact", "gain_db": -16},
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
    }
    if args.samples_only:
        # Check f=48 (Chamber 1), f=160 (Portal pass-through), f=230 (Chamber 2 Suraj gold beam), f=285 (Bass drop)
        cfg["sample_frames"] = [48, 160, 230, 285]
        voxelverse_cinema.run_voxelverse_blender(cfg)
        print("Sample frames rendered.")
        return

    voxelverse_cinema.run_voxelverse_blender(cfg)

    # Encode continuous 384-frame Blender sequence with subtle 35mm film grain & IG/Git-friendly bitrate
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

    # Cover from Solar Chamber peak frame (f=230 -> ~9.6s)
    c_src = FRAMES_DIR / "frame_0230.png"
    if c_src.exists():
        Image.open(c_src).convert("RGB").save(COVER_JPG, quality=94)
        reels_booster.generate_story_card(
            cover_path=COVER_JPG,
            title="4AM in Karachi",
            out_path=OUT_DIR / "story_card.jpg",
            handle="@vynox.lyrics",
            artist="Talha Anjum • Prod. Umair",
            lyric="Tu suraj ko chiraagh mat dikha...",
        )

    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(OUT_MP4)],
        text=True,
    ))
    print(f"VOXELVERSE PASS: {OUT_MP4} | {probe['streams'][0]['width']}x{probe['streams'][0]['height']} | "
          f"dur={float(probe['format']['duration']):.2f}s | size={OUT_MP4.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
