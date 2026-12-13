#!/usr/bin/env python3
"""
Edits `leaf_skit_final.mp4` into a punchy, high-retention Instagram Reel:
  - Trims dead silence tail (23.95s tight loop)
  - Audio-reactive top-anchored punch-zooms (never crops top subtitles) + peak micro-shake
  - Crisp mobile contrast/saturation grade + subtle vignette
  - EBU R128 loudness normalization (-14 LUFS) + +faststart H.264 encode
  - Cover frame + clean Story Promo Card + queue JSON staging
"""

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_MP4 = REPO_ROOT / "projects" / "cartoon-face-studio" / "output" / "leaf_skit_no_music.mp4"
OUT_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "nonchalant-leaf-edit" / "output"
RAW_EDIT_MP4 = OUT_DIR / "_raw_video.mp4"
FINAL_MP4 = OUT_DIR / "film_nonchalant-leaf-edit.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"
STORY_JPG = OUT_DIR / "story_card.jpg"
QUEUE_JSON = REPO_ROOT / "projects" / "queue" / "2026-12-13_01_nonchalant_leaf_edit.json"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import reels_booster  # noqa: E402


def extract_frame_rms(src: Path, fps: float, n_frames: int) -> np.ndarray:
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(src),
        "-f", "s16le", "-ac", "1", "-ar", "16000", "-",
    ])
    arr = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    hop = int(round(16000.0 / fps))
    win = max(512, hop * 2)
    rms = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        s = min(max(0, len(arr) - win), i * hop)
        seg = arr[s:s + win]
        rms[i] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
    p95 = max(1e-4, float(np.percentile(rms, 95)))
    norm = np.clip(rms / p95, 0.0, 1.0)
    # Fast attack, smooth decay
    sm = np.zeros_like(norm)
    cur = 0.0
    for i, v in enumerate(norm):
        cur = cur + (v - cur) * (0.55 if v > cur else 0.18)
        sm[i] = cur
    return sm


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(SRC_MP4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    max_frames = int(round(23.95 * fps))
    rms = extract_frame_rms(SRC_MP4, fps, max_frames)

    # Precompute subtle vignette mask
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.5)
    dy = (yy - H * 0.5) / (H * 0.5)
    vig = 1.0 - 0.18 * np.clip(dx * dx + dy * dy, 0.0, 1.3)
    vig = vig[:, :, None]

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(RAW_EDIT_MP4), fourcc, fps, (W, H))

    rng = np.random.default_rng(42)
    zoom_cur = 1.0
    f_idx = 0
    while f_idx < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        t = f_idx / fps
        e = float(rms[f_idx])

        # Target top-anchored punch-zoom on comedic energy peaks & climax (15s, 19-21s)
        climax = (14.8 <= t <= 16.2) or (19.0 <= t <= 21.0)
        target_zoom = 1.0 + (0.09 if climax else 0.055) * max(0.0, e - 0.35) / 0.65
        if climax:
            target_zoom = max(target_zoom, 1.08)
        zoom_cur = zoom_cur * 0.82 + target_zoom * 0.18

        # Micro-shake on climax spikes only
        shake_amp = 4.5 if (climax and e > 0.65) else 0.0
        sx = float(rng.uniform(-shake_amp, shake_amp)) if shake_amp else 0.0
        sy = float(rng.uniform(-shake_amp * 0.5, shake_amp * 0.5)) if shake_amp else 0.0

        cw = int(round(W / zoom_cur))
        ch = int(round(H / zoom_cur))
        # Keep y anchored near top so baked-in subtitle bar is NEVER clipped
        x0 = int(np.clip((W - cw) * 0.5 + sx, 0, W - cw))
        y0 = int(np.clip(sy, 0, max(0, H - ch)))
        crop = frame[y0:y0 + ch, x0:x0 + cw]
        resized = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4)

        # Crisp mobile grade + subtle vignette
        graded = np.clip(resized.astype(np.float32) * vig * 1.03 - 2.0, 0, 255).astype(np.uint8)
        writer.write(graded)
        f_idx += 1

    cap.release()
    writer.release()

    # Mux normalized crisp audio + faststart H.264 encode
    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(RAW_EDIT_MP4),
        "-i", str(SRC_MP4),
        "-t", "23.95",
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "eq=contrast=1.05:saturation=1.09,fade=t=in:st=0:d=0.15,fade=t=out:st=23.60:d=0.35",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=out:st=23.60:d=0.35",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(FINAL_MP4),
    ], check=True)
    RAW_EDIT_MP4.unlink(missing_ok=True)

    # Extract cover from climax frame (t=19.8s)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", "19.8", "-i", str(FINAL_MP4), "-frames:v", "1", str(COVER_JPG),
    ], check=True)

    reels_booster.generate_story_card(
        cover_path=COVER_JPG,
        title="Nonchalant Leaf",
        out_path=STORY_JPG,
        handle="@vynox.lyrics",
        artist="Cartoon Face Studio",
        lyric="See you in heaven brooo!",
    )

    queue_data = {
        "title": "Nonchalant Leaf (Punch Edit) | Cartoon Face Skit",
        "slot_type": "user_upload",
        "render_style": "cartoon_face_edit",
        "song_title": "Nonchalant Leaf",
        "artist": "Vynox Studio",
        "video_path": "projects/series-dhh-lyric-videos/nonchalant-leaf-edit/output/film_nonchalant-leaf-edit.mp4",
        "cover_path": "projects/series-dhh-lyric-videos/nonchalant-leaf-edit/output/cover.jpg",
        "duration": 23.95,
        "caption": (
            "Spiderman, Spiderman, come and hold my hand... 💀🍃\n\n"
            "Tag that one nonchalant friend who acts like nothing is happening 😂👇\n"
            "Wait till the end for \"See you in heaven brooo!\" 😭🔥\n\n"
            "Visuals: @vynox.lyrics • Cartoon Face Studio\n"
            "#nonchalantleaf #comedyreels #cartoonedit #spiderman #indianmemes #relatable #reelsindia"
        ),
        "first_lyric": "spiderman come and hold",
    }
    QUEUE_JSON.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(FINAL_MP4)],
        text=True,
    ))
    print(f"EDIT PASS: {FINAL_MP4} | {probe['streams'][0]['width']}x{probe['streams'][0]['height']} | "
          f"dur={float(probe['format']['duration']):.2f}s | size={FINAL_MP4.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
