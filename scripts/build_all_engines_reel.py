#!/usr/bin/env python3
"""
Unified All-Engines Showcase Reel Builder (@vynox.lyrics)
Produces ONE single 1080x1920 Reel uniting every engine in the stack:
  1. Sculta (sculta-3d WASM CAD) -> watertight PBR 3D hero GLB sculpture
  2. VisionEngine -> pre-render lighting/palette classification
  3. 2D AEP Cinema Engine -> Deep Glow bloom + Rainbow Prism Flare + S-Curve grade + film grain
  4. Engine B (Depth Anything V2 ONNX) -> Z-depth extraction + 3D spatial parallax bokeh clip
  5. Engine A (Three.js WebGL Headless Chrome) -> loads Sculta GLB + Depth mesh + Dopamine Rig
  6. Blender 4.2.23 LTS (BLENDER_EEVEE_NEXT) -> volumetric god-rays, wet obsidian reflections, f/2.0 DOF bokeh, Fog Glow compositor, saved `.blend`
  7. Master Weighted Audio + SFX -> Kushagra chorus + sub_swell/kick_impact/tick_snap + beat envelope
  8. Dual-Engine Kinetic Typography + Illusion-of-Life easing + half-res specular bloom + Story Promo Card
"""

import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine3d"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import aep_cinema_engine  # noqa: E402
import blender_cinema  # noqa: E402
import dual_engine_lyric_generator as delg  # noqa: E402
import reels_booster  # noqa: E402
import studio  # noqa: E402
from vision_engine import vision_engine  # noqa: E402

W, H = 1080, 1920
FPS = 30
DURATION = 19.2
START_SEC = 32.8

PROJ_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "finding-her-all-engines"
SCENES_DIR = PROJ_DIR / "scenes"
AUDIO_DIR = PROJ_DIR / "audio"
OUT_DIR = PROJ_DIR / "output"
SCULTA_DIR = PROJ_DIR / "sculta_assets"
BLENDER_DIR = PROJ_DIR / "blender_assets"
WORK_DIR = REPO_ROOT / "engine3d" / ".tmp" / "finding-her-all-engines"

TRACK = {
    "slug": "finding-her-all-engines",
    "title": "Finding Her — Kushagra | All-Engines Showcase Reel",
    "song_title": "Finding Her",
    "artist": "Kushagra • Bharath • Saaheal",
    "duration": DURATION,
    "fps": FPS,
    "accent_hex": 0xE8222A,
    "sfx_cues": [
        {"t": 0.12, "type": "bulb_click", "gain_db": -16},
        {"t": 4.20, "type": "sub_swell", "dur": 0.65, "gain_db": -15},
        {"t": 4.80, "type": "kick_impact", "gain_db": -14},
        {"t": 8.40, "type": "sub_swell", "dur": 0.70, "gain_db": -14},
        {"t": 9.10, "type": "kick_impact", "gain_db": -13},
        {"t": 13.15, "type": "tick_snap", "gain_db": -15},
    ],
    "beats": [
        {
            "id": "fh1", "start": 0.2, "end": 4.7, "mode": "mirror",
            "setup": "Jaana, mere", "impact": "SAWAALON KA MANZAR TU",
            "impact_t": 1.1, "style": "crimson_mirror",
        },
        {
            "id": "fh2", "start": 4.7, "end": 9.0, "mode": "capsule",
            "setup": "Haan, main sookha sa", "words": ["saara", "samandar", "tu..."],
            "impact_t": 5.8,
        },
        {
            "id": "fh3", "start": 9.0, "end": 13.1, "mode": "echo",
            "setup": "Haan, gulabi si surkhi", "impact": "JO DIKHTI THI",
            "impact_t": 10.1, "style": "ivory_echo",
        },
        {
            "id": "fh4", "start": 13.1, "end": 19.2, "mode": "mirror",
            "setup": "Phir se dikh jaye to", "impact": "JI BHAR KE SAAH BHAR LOON",
            "impact_t": 14.3, "style": "crimson_mirror",
        },
    ],
    "caption": (
        "Jaana, mere sawaalon ka manzar tu... 🌅🕯️\n\n"
        "Every Vynox engine fused into one cut: Blender 4.2 + Sculta 3D + Depth Anything V2 + Three.js WebGL + AEP Cinema.\n"
        "Comment WALLPAPER for HD lockscreens 📲✨\n\n"
        "Visuals: @vynox.lyrics • Finding Her — Kushagra\n"
        "#findingher #kushagra #blender3d #sculta #threejs #3dcinema #2danime #lyricreels"
    ),
}


def apply_top_scrim(rgb: np.ndarray, max_darken: float = 0.52) -> np.ndarray:
    """Subtle top-sky vignette so upper-third lyrics stay ultra-legible over bright sunset skies."""
    out = rgb.astype(np.float32)
    ys = np.linspace(max_darken, 0.0, 560, dtype=np.float32)[:, None, None]
    out[:560] *= (1.0 - ys)
    return np.clip(out, 0, 255).astype(np.uint8)


def ensure_sculta_glb() -> Path:
    glb = SCULTA_DIR / "monolith_astrolabe.glb"
    if glb.exists() and glb.stat().st_size > 10_000:
        return glb
    raise FileNotFoundError(f"Missing Sculta sculpture GLB at {glb}")


def main():
    for d in (SCENES_DIR, AUDIO_DIR, OUT_DIR, WORK_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Verify Sculta GLB + VisionEngine classification
    glb_path = ensure_sculta_glb()
    s1_jpg = SCENES_DIR / "scene_1.jpg"
    s2_jpg = SCENES_DIR / "scene_2.jpg"
    for p in (s1_jpg, s2_jpg):
        if not p.exists():
            raise FileNotFoundError(f"Missing scene plate: {p}")
    print(f"[1/6] Sculta GLB ready ({glb_path.stat().st_size // 1024} KB) | "
          f"VisionEngine S1={vision_engine.classify_image_path(str(s1_jpg))}, "
          f"S2={vision_engine.classify_image_path(str(s2_jpg))}")

    # 2. Master Weighted Audio + SFX
    raw_wav = AUDIO_DIR / "clip_raw.wav"
    master_wav = AUDIO_DIR / "master.wav"
    probe_mp3 = REPO_ROOT / "engine3d" / ".tmp" / "all_engines_probe" / "finding.mp3"
    if not raw_wav.exists() or raw_wav.stat().st_size < 100_000:
        if probe_mp3.exists():
            subprocess.run(
                ["ffmpeg", "-y", "-ss", str(START_SEC), "-t", str(DURATION), "-i", str(probe_mp3), str(raw_wav)],
                check=True, capture_output=True,
            )
        else:
            delg.download_and_trim_audio("dHDkRGoMv5U", START_SEC, DURATION, raw_wav)
    delg.build_weighted_audio(raw_wav, master_wav, TRACK["sfx_cues"])
    print(f"[2/6] Audio master built ({DURATION}s + SFX cues)")

    # 3. Act I — 2D AEP Cinema Engine (Deep Glow + Rainbow Prism Flare + S-Curve)
    s1_rgb = delg.load_custom_scene_plate(PROJ_DIR, 1)
    s1_bgr = cv2.cvtColor(s1_rgb, cv2.COLOR_RGB2BGR)
    s1_bgr = aep_cinema_engine.apply_deep_glow(s1_bgr, threshold=185, bloom_factor=0.55)
    s1_bgr = aep_cinema_engine.apply_cinema_grade(s1_bgr, lift=10, contrast=1.08)
    s1_aep_rgb = apply_top_scrim(cv2.cvtColor(s1_bgr, cv2.COLOR_BGR2RGB), max_darken=0.56)
    prism_flare_rgb = cv2.cvtColor(
        aep_cinema_engine.generate_rainbow_prism_flare(W, H, intensity=0.26, blur_radius=35),
        cv2.COLOR_BGR2RGB,
    )
    print("[3/6] Act I ready: 2D AEP Cinema Engine + Rainbow Prism Flare")

    # 4. Act II — Engine B (Depth Anything V2 ONNX Neural Z-Depth + Spatial Parallax Orbit Dolly)
    s2_rgb = apply_top_scrim(delg.load_custom_scene_plate(PROJ_DIR, 2), max_darken=0.56)
    s2_png = WORK_DIR / "s2_scrim.png"
    par2_mp4 = WORK_DIR / "par_s2.mp4"
    Image.fromarray(s2_rgb).save(s2_png)
    studio.render_parallax_clip(s2_png, par2_mp4, motion_type="orbit_dolly", duration=3.8, fps=FPS, bokeh_strength=0.34)
    s2_frames = delg.read_clip_frames(par2_mp4)
    print(f"[4/6] Act II ready: Engine B Depth Anything V2 Parallax ({len(s2_frames)} frames)")

    # 5. Act III — Sculta 3D GLB + Engine A (Three.js WebGL PBR) + Engine B Depth Mesh + Dopamine Rig
    s3_bg_png = WORK_DIR / "s3_moonlit_bg.png"
    d3_png = WORK_DIR / "d3_moonlit_depth.png"
    vfx3_mp4 = WORK_DIR / "vfx_sculta_s3.mp4"
    delg.render_scene_plate(s3_bg_png, "moonlit_arch")
    studio.extract_depth(s3_bg_png, d3_png)
    studio.render_vfx_scene({
        "bg": str(s3_bg_png.relative_to(REPO_ROOT)),
        "depth": str(d3_png.relative_to(REPO_ROOT)),
        "depthScale": 1.65,
        "depthBias": -0.65,
        "bgEmissive": 0.62,
        "meshSegX": 96,
        "meshSegY": 170,
        "shadowMap": True,
        "shadowOpacity": 0.40,
        "floorY": -0.95,
        "bgColor": 0x040407,
        "fogColor": 0x070205,
        "fogDensity": 0.038,
        "cameraStart": [0, 1.35, 5.1],
        "lookAt": [0, 1.05, 0],
        "cameraMode": "dolly_push",
        "cameraStrength": 0.78,
        "particles": True,
        "particleCount": 160,
        "particleColor": 0xFFB084,
        "models": [
            {
                "model": str(glb_path.relative_to(REPO_ROOT)),
                "targetHeight": 1.85,
                "startPos": [0.0, -0.58, 0.75],
                "endPos": [0.0, -0.45, 0.92],
                "rotY": 0.35,
                "spinY": 0.95,
                "bobAmp": 0.07,
                "bobFreq": 1.5,
            }
        ],
        "dopamineStage": {
            "accentColor": 0xE8222A,
            "spotPulse": True,
            "spotIntensity": 30.0,
            "orbPos": [0, 4.35, -1.2],
            "orbRadius": 0.26,
            "ringRadius": 0.42,
        },
        "duration": 3.2,
        "fps": FPS,
        "width": W,
        "height": H,
        "output": str(vfx3_mp4.relative_to(REPO_ROOT)),
    })
    s3_frames = delg.read_clip_frames(vfx3_mp4)
    print(f"[5/7] Act III ready: Sculta GLB + Engine A Three.js WebGL + Depth Mesh ({len(s3_frames)} frames)")

    # 6. Act IV Climax — Blender 4.2.23 LTS Volumetric EEVEE Next + Wet Reflections + Compositor Glare
    blender_mp4 = WORK_DIR / "blender_climax_s4.mp4"
    blend_scene = BLENDER_DIR / "monolith_scene.blend"
    blender_cinema.render_blender_cinema(
        glb_path=glb_path,
        out_path=blender_mp4,
        blend_out=blend_scene,
        duration=2.0,
        fps=FPS,
        width=W,
        height=H,
        samples=8,
    )
    s4_frames = [apply_top_scrim(f, max_darken=0.45) for f in delg.read_clip_frames(blender_mp4)]
    print(f"[6/7] Act IV ready: Blender 4.2.23 Volumetric EEVEE Next ({len(s4_frames)} frames, saved {blend_scene.name})")

    # 7. Composite All 4 Acts + Illusion-of-Life Upper Kinetic Typography + Optical Bloom -> MP4
    print("[7/7] Compositing 4-Act All-Engines showcase + optical bloom + grain -> MP4...")
    fonts = {
        "serif_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 48),
        "serif_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 62),
        "impact_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 74),
        "impact_md": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 92),
        "impact_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 124),
        "pill_word": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 58),
        "pill_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 46),
    }

    total_frames = int(round(DURATION * FPS))
    beat_env = delg.load_beat_envelope(master_wav, FPS, total_frames)
    cut1_t = 4.7
    cut2_t = 9.0
    cut3_t = 13.1

    out_mp4 = OUT_DIR / f"film_{TRACK['slug']}.mp4"
    cover_jpg = OUT_DIR / "cover.jpg"
    # Pick Act IV Blender 4.2 climax impact frame showing volumetric rays + Sculta GLB + lyric!
    cover_idx = min(total_frames - 1, int(14.8 * FPS))

    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    grain_rng = np.random.default_rng(2026)

    for idx in range(total_frames):
        t = idx / FPS
        pulse = float(beat_env[idx])
        if t < cut1_t:
            # Act I: 2D AEP Cinema Engine + Rainbow Prism Flare + Ken Burns
            base = delg.sample_2d_ken_burns(s1_aep_rgb, t, cut1_t, 1).astype(np.float32)
            base = base * (1.0 + max(0.0, pulse - 0.35) * 0.08) + prism_flare_rgb * (0.65 + 0.35 * math.sin(t * 0.9))
            comp = delg.render_lyric_overlay(np.clip(base, 0, 255).astype(np.uint8), t, DURATION, TRACK, fonts, theme="2d_amber")
            fin = comp.astype(np.float32)
        elif t < cut2_t:
            # Act II: Engine B Depth Anything V2 Spatial Parallax + Subtle Prism Glint
            base = delg.sample_pingpong(s2_frames, idx).astype(np.float32)
            base = base * (1.0 + max(0.0, pulse - 0.35) * 0.08) + prism_flare_rgb * 0.30
            comp = delg.render_lyric_overlay(np.clip(base, 0, 255).astype(np.uint8), t, DURATION, TRACK, fonts, theme="2d_amber")
            fin = comp.astype(np.float32)
        elif t < cut3_t:
            # Act III: Sculta GLB + Engine A Three.js WebGL + Depth Mesh + Half-Res Specular Bloom
            base = delg.sample_pingpong(s3_frames, idx)
            if pulse > 0.35:
                base = np.clip(base.astype(np.float32) * (1.0 + 0.12 * (pulse - 0.35)), 0, 255).astype(np.uint8)
            comp = delg.render_lyric_overlay(base, t, DURATION, TRACK, fonts, theme="3d_crimson")
            small = cv2.resize(comp, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
            bright = np.maximum(0.0, small - 95.0) / 160.0
            bloom = cv2.resize(cv2.GaussianBlur(bright, (0, 0), sigmaX=9.0, sigmaY=9.0) * 88.0, (W, H), interpolation=cv2.INTER_LINEAR)
            fin = comp.astype(np.float32) + bloom
        else:
            # Act IV Climax: Blender 4.2.23 LTS Volumetric EEVEE Next + Wet Reflections + Specular Bloom
            base = delg.sample_pingpong(s4_frames, idx)
            if pulse > 0.35:
                base = np.clip(base.astype(np.float32) * (1.0 + 0.10 * (pulse - 0.35)), 0, 255).astype(np.uint8)
            comp = delg.render_lyric_overlay(base, t, DURATION, TRACK, fonts, theme="3d_crimson")
            small = cv2.resize(comp, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
            bright = np.maximum(0.0, small - 105.0) / 150.0
            bloom = cv2.resize(cv2.GaussianBlur(bright, (0, 0), sigmaX=8.0, sigmaY=8.0) * 65.0, (W, H), interpolation=cv2.INTER_LINEAR)
            fin = comp.astype(np.float32) + bloom

        if t < 0.30:
            fin *= delg.arrive_ease(t / 0.30)
        elif t > DURATION - 0.45:
            fin *= (1.0 - delg.leave_ease((t - (DURATION - 0.45)) / 0.45))

        noise = grain_rng.integers(-3, 4, size=(H, W, 1), dtype=np.int16)
        frame_u8 = np.clip(fin.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        if idx == cover_idx:
            Image.fromarray(frame_u8).save(cover_jpg, quality=94)
        proc.stdin.write(frame_u8.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with status {rc}")

    # Generate Story Promo Card via Reels Booster
    story_card = reels_booster.generate_story_card(
        cover_path=cover_jpg,
        title=TRACK["song_title"],
        out_path=OUT_DIR / "story_card.jpg",
        handle="@vynox.lyrics",
        artist=TRACK["artist"],
        lyric="Jaana, mere sawaalon ka manzar tu...",
    )

    # Cleanup temp files
    for f in (s2_png, par2_mp4, s3_bg_png, d3_png, vfx3_mp4, blender_mp4):
        if f.exists():
            f.unlink()

    # Final QA check
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(out_mp4)],
        text=True,
    ))
    streams = {s["codec_type"]: s for s in probe.get("streams", [])}
    v = streams.get("video", {})
    assert v.get("width") == W and v.get("height") == H and "audio" in streams, f"QA FAIL on {out_mp4}"
    actual_dur = float(probe["format"]["duration"])
    print(f"ALL-ENGINES PASS: {out_mp4} ({W}x{H}, dur={actual_dur:.2f}s, size={out_mp4.stat().st_size / (1024*1024):.1f} MB)")
    print(f"Cover: {cover_jpg} | Story Card: {story_card}")


if __name__ == "__main__":
    main()
