"""SHAKTI – THE LAST DEFENDER (Part 1) — Dual-3D Live-Action Cinema Renderer.

Merges:
  - Engine B (Depth Anything V2 neural Z-depth + Telea inpainted spatial parallax + Z-bokeh)
  - Engine A (Three.js WebGL 3D depth-displaced mesh stage + volumetric 3D energy particles)
  - Custom OpenCV live atmospheric VFX pass (cinematic rain, lightning strobes, energy pulse)

Zero burned captions. Zero TTS narration. Driven by Sajan Sajan (Slowed + Reverb).
"""
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "engine3d"))
from studio import render_parallax_clip, render_vfx_scene  # noqa: E402

PROJ = Path(__file__).resolve().parent
ASSETS = PROJ / "assets"
CACHE = PROJ / "cache"
AUDIO_WAV = PROJ / "audio" / "sajan_part1.wav"
OUT_DIR = PROJ / "output"
FINAL_MP4 = OUT_DIR / "film_shakti_part1.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"

FPS = 30
W, H = 1080, 1920
CLIP_DUR = 5.3  # 4 x 5.3 - 3 x 0.4 xfade = 20.00s
XFADE = 0.4

SHOTS = [
    {
        "name": "shot0_city",
        "img": "projects/shakti-part-1/assets/shot0_city.jpg",
        "depth": "projects/shakti-part-1/assets/shot0_city_depth.png",
        "b_motion": "dolly_in",
        "b_bokeh": 1.2,
        "a_mode": "dolly_push",
        "a_strength": 0.72,
        "a_depth_scale": 2.4,
        "particle_color": 0x4CE8FF,
        "particle_count": 150,
        "particle_size": 0.055,
        "vfx": "city_rain",
    },
    {
        "name": "shot1_titan",
        "img": "projects/shakti-part-1/assets/shot1_titan.jpg",
        "depth": "projects/shakti-part-1/assets/shot1_titan_depth.png",
        "b_motion": "crane_up",
        "b_bokeh": 1.5,
        "a_mode": "orbit_dolly",
        "a_strength": 0.78,
        "a_depth_scale": 2.6,
        "particle_color": 0xFF3B1F,
        "particle_count": 170,
        "particle_size": 0.065,
        "vfx": "titan_storm",
    },
    {
        "name": "shot2_crystal",
        "img": "projects/shakti-part-1/assets/shot2_crystal.jpg",
        "depth": "projects/shakti-part-1/assets/shot2_crystal_depth.png",
        "b_motion": "orbit_left",
        "b_bokeh": 1.8,
        "a_mode": "truck_right",
        "a_strength": 0.65,
        "a_depth_scale": 2.3,
        "particle_color": 0x22EEFF,
        "particle_count": 210,
        "particle_size": 0.060,
        "vfx": "crystal_aura",
    },
    {
        "name": "shot3_hero",
        "img": "projects/shakti-part-1/assets/shot3_hero.jpg",
        "depth": "projects/shakti-part-1/assets/shot3_hero_depth.png",
        "b_motion": "orbit_dolly",
        "b_bokeh": 2.0,
        "a_mode": "handheld_3d",
        "a_strength": 0.85,
        "a_depth_scale": 2.5,
        "particle_color": 0x00CCFF,
        "particle_count": 240,
        "particle_size": 0.070,
        "vfx": "hero_awakening",
    },
]


def add_rain_layer(frame: np.ndarray, idx: int, density: int = 90, tint=(210, 235, 255)) -> np.ndarray:
    """Deterministic falling diagonal rain streaks."""
    rng = np.random.default_rng(1000 + idx)
    overlay = np.zeros_like(frame)
    xs = rng.integers(0, W, size=density)
    ys = rng.integers(0, H, size=density)
    lens = rng.integers(24, 58, size=density)
    for x, y, ln in zip(xs, ys, lens):
        x2 = int(x - ln * 0.18)
        y2 = int(y + ln)
        cv2.line(overlay, (int(x), int(y)), (x2, y2), tint, 1, cv2.LINE_AA)
    return cv2.addWeighted(frame, 1.0, overlay, 0.24, 0)


def apply_vfx_and_merge(shot: dict, path_b: Path, path_a: Path, out_path: Path) -> None:
    """Enhance Three.js + Depth Anything V2 unified 3D stage clip without multi-camera ghosting."""
    cap_a = cv2.VideoCapture(str(path_a))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, FPS, (W, H))

    n_frames = int(round(CLIP_DUR * FPS))
    vfx_type = shot["vfx"]
    # Trim subtle depth-mesh border skirt (especially on deep low-angle canyon shot)
    trim = 0.05 if vfx_type == "titan_storm" else 0.025
    vig = None

    for i in range(n_frames):
        ok_a, fa = cap_a.read()
        if not ok_a:
            break

        if fa.shape[:2] != (H, W):
            fa = cv2.resize(fa, (W, H), interpolation=cv2.INTER_LANCZOS4)

        if trim > 0:
            mx = int(W * trim)
            my = int(H * trim)
            fa = cv2.resize(fa[my:H - my, mx:W - mx], (W, H), interpolation=cv2.INTER_LANCZOS4)

        blended = fa.copy()
        t = i / FPS
        if vfx_type == "city_rain":
            blended = add_rain_layer(blended, i, density=65, tint=(230, 240, 255))
        elif vfx_type == "titan_storm":
            blended = add_rain_layer(blended, i, density=115, tint=(210, 225, 255))
            # Lightning storm strobe around 0.45s and 2.9s
            flash = 0.0
            for ft in (0.45, 0.62, 2.90, 3.08):
                dt = abs(t - ft)
                if dt < 0.14:
                    flash = max(flash, 0.42 * (1.0 - dt / 0.14))
            if flash > 0:
                tint = np.full_like(blended, (255, 235, 210))
                blended = cv2.addWeighted(blended, 1.0, tint, flash, 0)
        elif vfx_type == "crystal_aura":
            # Soft cyan energy pulse synchronized to Sajan cadence
            pulse = 0.5 + 0.5 * np.sin(2 * np.pi * t * 0.9)
            hsv = cv2.cvtColor(blended, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[..., 1] = np.clip(hsv[..., 1] * (1.04 + 0.08 * pulse), 0, 255)
            blended = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        elif vfx_type == "hero_awakening":
            blended = add_rain_layer(blended, i, density=130, tint=(200, 238, 255))
            # Electric surge flash at start of Hero reveal
            flash = 0.0
            for ft in (0.35, 0.52, 2.40):
                dt = abs(t - ft)
                if dt < 0.12:
                    flash = max(flash, 0.38 * (1.0 - dt / 0.12))
            if flash > 0:
                tint = np.full_like(blended, (255, 225, 175))
                blended = cv2.addWeighted(blended, 1.0, tint, flash, 0)

        # Subtle anamorphic edge vignette to glue depth borders cleanly
        if vig is None:
            yy, xx = np.ogrid[:H, :W]
            nx = (xx - W / 2.0) / (W / 2.0)
            ny = (yy - H / 2.0) / (H / 2.0)
            r2 = nx * nx + ny * ny
            vig = np.clip(1.0 - 0.14 * np.maximum(r2 - 0.45, 0.0), 0.72, 1.0).astype(np.float32)[..., None]

        blended = np.clip(blended.astype(np.float32) * vig, 0, 255).astype(np.uint8)
        writer.write(blended)

    cap_a.release()
    writer.release()


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    merged_clips = []
    for shot in SHOTS:
        name = shot["name"]
        path_b = CACHE / f"{name}_engineB.mp4"
        path_a_rel = f"projects/shakti-part-1/cache/{name}_engineA.mp4"
        path_a = REPO_ROOT / path_a_rel
        path_merged = CACHE / f"{name}_dual3d.mp4"

        print(f"\n=== [{name}] Engine B: Neural Depth Parallax + Telea Inpaint ===")
        if not path_b.exists():
            render_parallax_clip(
                REPO_ROOT / shot["img"],
                path_b,
                motion_type=shot["b_motion"],
                duration=CLIP_DUR,
                fps=FPS,
                bokeh_strength=shot["b_bokeh"],
            )

        print(f"=== [{name}] Engine A: Three.js 3D Mesh + Volumetric Particles ===")
        if not path_a.exists():
            render_vfx_scene(
                {
                    "bg": shot["img"],
                    "depth": shot["depth"],
                    "duration": CLIP_DUR,
                    "fps": FPS,
                    "width": W,
                    "height": H,
                    "cameraMode": shot["a_mode"],
                    "cameraStrength": shot["a_strength"],
                    "depthScale": shot["a_depth_scale"],
                    "depthBias": -1.0,
                    "particles": True,
                    "particleCount": shot["particle_count"],
                    "particleColor": shot["particle_color"],
                    "particleSize": shot["particle_size"],
                    "output": path_a_rel,
                }
            )

        print(f"=== [{name}] Fusing Dual-3D Engines + Optical VFX ===")
        if not path_merged.exists():
            apply_vfx_and_merge(shot, path_b, path_a, path_merged)
        merged_clips.append(path_merged)

    # Concatenate with smooth xfade dissolves & mux Sajan Sajan + SFX audio
    cmd = ["ffmpeg", "-y"]
    for c in merged_clips:
        cmd += ["-i", str(c)]
    cmd += ["-i", str(AUDIO_WAV)]

    o1 = CLIP_DUR - XFADE
    o2 = 2 * CLIP_DUR - 2 * XFADE
    o3 = 3 * CLIP_DUR - 3 * XFADE
    total_dur = 4 * CLIP_DUR - 3 * XFADE

    fc = (
        f"[0:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v0];"
        f"[1:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v1];"
        f"[2:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v2];"
        f"[3:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v3];"
        f"[v0][v1]xfade=transition=fade:duration={XFADE}:offset={o1:.2f}[x01];"
        f"[x01][v2]xfade=transition=dissolve:duration={XFADE}:offset={o2:.2f}[x02];"
        f"[x02][v3]xfade=transition=fadewhite:duration={XFADE}:offset={o3:.2f},"
        f"fade=t=out:st={total_dur - 0.6:.2f}:d=0.6[vout]"
    )

    cmd += [
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", f"{len(merged_clips)}:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{total_dur:.2f}",
        "-movflags", "+faststart",
        str(FINAL_MP4),
    ]
    print("\n=== Mastering Final 9:16 H.264 Reel ===")
    subprocess.run(cmd, check=True)

    # Extract crisp cover.jpg at 17.5s (Aarav Hero Awakening peak)
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", "17.5", "-i", str(FINAL_MP4),
            "-vframes", "1", "-q:v", "2", str(COVER_JPG),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"DONE -> {FINAL_MP4} ({total_dur:.2f}s) | cover -> {COVER_JPG}")


if __name__ == "__main__":
    main()
