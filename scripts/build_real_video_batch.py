#!/usr/bin/env python3
"""
Batch-renders 3 Real-Video + Forward-Depth Floating-Lyric Reels:
  1. Husn — Anuv Jain (rainy night city lights)
  2. Agency — Talha Anjum • Rap Demon (4K dark storm clouds)
  3. Baarishein — Anuv Jain (rainy night city lights)
"""

import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import build_tu_hai_kahan_real as base_engine  # noqa: E402
import reels_booster  # noqa: E402

FPS = 30
DURATION = 16.0
W, H = 1080, 1920

RAIN_CLIP = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "tu-hai-kahan-real" / "clips" / "clip2.mp4"
RAIN2_CLIP = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "baarishein-real" / "clips" / "clip_rain2.mp4"
CLOUD_CLIP = Path("/home/pratik/Downloads/225775.mp4")

BATCH = [
    {
        "slug": "husn-real",
        "queue_file": "2026-12-26_01_husn_real.json",
        "title": "Husn — Anuv Jain | Floating Lyrics Real-Video Reel",
        "song_title": "Husn",
        "artist": "Anuv Jain",
        "slot_type": "ai_2d_lyric",
        "clip": RAIN_CLIP,
        "cover_t": 7.5,
        "story_lyric": "Mere husn ke ilaava kabhi dil bhi maang lo na...",
        "first_lyric": "mere husn ke ilaava",
        "caption": (
            "Mere husn ke ilaava kabhi dil bhi maang lo na... 🌧️🥀\n\n"
            "Comment HUSN to get this 4K rainy-night lockscreen in your DM 📲🎧\n"
            "Tag someone who needs to hear this tonight 👇\n\n"
            "Visuals: @vynox.lyrics • Husn — Anuv Jain\n"
            "#husn #anuvjain #floatinglyrics #rainynight #indieindia #lyricreels #reelsindia"
        ),
        "lyrics": [
            {"start": 0.30, "end": 3.40, "top": "MERE HUSN KE ILAAVA", "main": "KABHI DIL BHI MAANG LO NA", "gold": False},
            {"start": 3.45, "end": 6.75, "top": "HAYE, PAL MEIN", "main": "MAIN PIGHAL JAAUN, HAAN", "gold": True},
            {"start": 6.80, "end": 10.20, "top": "AB AISA NA KARO KE", "main": "DIL JUD NA PAAYE WAAPIS", "gold": False},
            {"start": 10.25, "end": 13.10, "top": "TERI BAATON SE", "main": "BIKHAR JAAUN, HAAN", "gold": True},
            {"start": 13.15, "end": 16.00, "top": "MAANA ZAMAANA HAI DEEWANA", "main": "TERE LIYE MAIN KAAFI HOON", "gold": True},
        ],
    },
    {
        "slug": "agency-real",
        "queue_file": "2026-12-26_02_agency_real.json",
        "title": "Agency — Talha Anjum • Rap Demon | Floating Lyrics Real-Video Reel",
        "song_title": "Agency",
        "artist": "Talha Anjum • Rap Demon • Umair",
        "slot_type": "ai_3d_lyric",
        "clip": CLOUD_CLIP,
        "cover_t": 5.5,
        "story_lyric": "Pull up on you like agency, deta asraat manfi...",
        "first_lyric": "pull up on you like agency",
        "caption": (
            "Pull up on you like agency, deta asraat manfi. 🌑⚡\n\n"
            "Comment AGENCY for this 4K storm-cloud lockscreen in your DM 📲🔥\n"
            "Talha Anjum or Rap Demon — who bodied this beat? 👇\n\n"
            "Visuals: @vynox.lyrics • Agency — Talha Anjum • Rap Demon\n"
            "#agency #talhaanjum #rapdemon #umair #desihiphop #dhh #floatinglyrics #reelsindia"
        ),
        "lyrics": [
            {"start": 0.30, "end": 2.50, "top": "PULL UP ON YOU", "main": "LIKE AGENCY", "gold": True},
            {"start": 2.55, "end": 4.80, "top": "DETA ASRAAT", "main": "MANFI", "gold": False},
            {"start": 4.85, "end": 7.15, "top": "TUJHME DAR HAI", "main": "I CAN SENSE IT", "gold": True},
            {"start": 7.20, "end": 9.80, "top": "COME TO YOUR", "main": "SENSES", "gold": False},
            {"start": 9.85, "end": 12.80, "top": "MAIN FUTURE AUR TU", "main": "PAST TENSES", "gold": True},
            {"start": 12.85, "end": 16.00, "top": "TALHA ANJUM", "main": "RAP DEMON • UMAIR", "gold": True},
        ],
    },
    {
        "slug": "baarishein-real",
        "queue_file": "2026-12-26_03_baarishein_real.json",
        "title": "Baarishein — Anuv Jain | Floating Lyrics Real-Video Reel",
        "song_title": "Baarishein",
        "artist": "Anuv Jain",
        "slot_type": "ai_2d_lyric",
        "clip": RAIN2_CLIP,
        "cover_t": 8.0,
        "story_lyric": "Dil ke darmiyaan baarishein hain, baarishein...",
        "first_lyric": "sun zara mere paas aa",
        "caption": (
            "Dil ke darmiyaan baarishein hain, baarishein... 🌧️🤍\n\n"
            "Comment RAIN to get this 4K rainy-night lockscreen in your DM 📲🎧\n"
            "Save this for your late-night drive. 🌙\n\n"
            "Visuals: @vynox.lyrics • Baarishein — Anuv Jain\n"
            "#baarishein #anuvjain #floatinglyrics #rainyday #indieindia #lyricreels #reelsindia"
        ),
        "lyrics": [
            {"start": 0.35, "end": 3.50, "top": "SUN ZARA", "main": "MERE PAAS AA", "gold": False},
            {"start": 3.55, "end": 6.80, "top": "AB BAITHE HAIN", "main": "HUM BHI YAHAAN", "gold": True},
            {"start": 6.85, "end": 10.10, "top": "DIL KE DARMIYAAN", "main": "BAARISHEIN HAIN", "gold": True},
            {"start": 10.15, "end": 13.10, "top": "TERI HI BAATON PE", "main": "SAJA LI HAI DUNIYA", "gold": False},
            {"start": 13.15, "end": 16.00, "top": "DIL KE DARMIYAAN", "main": "BAARISHEIN", "gold": True},
        ],
    },
]


def load_bg_frames(clip_path: Path, max_frames: int = 480) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(clip_path))
    frames = []
    while len(frames) < max_frames:
        ok, fr = cap.read()
        if not ok:
            break
        sh, sw = fr.shape[:2]
        cw = int(round(sh * 9 / 16))
        x0 = (sw - cw) // 2
        frames.append(cv2.resize(fr[:, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LANCZOS4))
    cap.release()
    return frames


def render_item(item: dict, bg_cache: dict[Path, list[np.ndarray]]) -> None:
    proj_dir = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / item["slug"]
    audio_wav = proj_dir / "audio" / "clip_raw.wav"
    out_dir = proj_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_mp4 = out_dir / "_raw_video.mp4"
    final_mp4 = out_dir / f"film_{item['slug']}.mp4"
    cover_jpg = out_dir / "cover.jpg"
    story_jpg = out_dir / "story_card.jpg"
    queue_json = REPO_ROOT / "projects" / "queue" / item["queue_file"]

    total_frames = int(round(FPS * DURATION))
    rms = base_engine.extract_rms(audio_wav, FPS, total_frames)
    src_frames = bg_cache[item["clip"]]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.5)
    dy = (yy - H * 0.5) / (H * 0.5)
    vig = (1.0 - 0.30 * np.clip(dx * dx + dy * dy, 0.0, 1.3))[:, :, None]

    writer = cv2.VideoWriter(str(raw_mp4), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    n_src = len(src_frames)

    for f_idx in range(total_frames):
        t = f_idx / FPS
        e = float(rms[f_idx])
        idx = f_idx % (2 * n_src - 2)
        if idx >= n_src:
            idx = 2 * n_src - 2 - idx
        raw_bg = src_frames[idx]
        pov_zoom = 1.0 + 0.08 * ((t % 4.0) / 4.0)
        cw_bg, ch_bg = int(round(W / pov_zoom)), int(round(H / pov_zoom))
        bx0, by0 = (W - cw_bg) // 2, (H - ch_bg) // 2
        bg_zoomed = cv2.resize(raw_bg[by0:by0 + ch_bg, bx0:bx0 + cw_bg], (W, H), interpolation=cv2.INTER_LINEAR)
        bg = np.clip(bg_zoomed.astype(np.float32) * 0.62 * vig, 0, 255).astype(np.uint8)
        bg_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert("RGBA")

        for lyr in item["lyrics"]:
            s_t, e_t = lyr["start"], lyr["end"]
            if not (s_t - 0.45 <= t <= e_t + 0.20):
                continue
            dur_l = max(0.5, e_t - s_t)
            prog = (t - s_t) / dur_l
            if prog < 0.0:
                u = max(0.0, (t - (s_t - 0.45)) / 0.45)
                sc = 0.55 + 0.25 * u
                alpha = 0.55 * u
                y_off = int(round(-45 * (1.0 - u)))
            elif prog <= 1.0:
                sc = 0.80 + 0.26 * prog
                alpha = min(1.0, 0.55 + 0.45 * min(1.0, prog / 0.25))
                y_off = int(round(12 * prog + math.sin(t * 2.1) * 7.0))
            else:
                u = min(1.0, (t - e_t) / 0.20)
                sc = 1.06 + 0.28 * u
                alpha = max(0.0, 1.0 - u)
                y_off = int(round(12 + 38 * u))

            ov = base_engine.render_lyric_overlay(lyr["top"], lyr["main"], lyr["gold"], alpha, e)
            nw, nh = max(1, int(round(W * sc))), max(1, int(round(H * sc)))
            ov_scaled = ov.resize((nw, nh), Image.Resampling.BILINEAR)
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dx_float = int(round(math.sin(t * 1.1) * 4.0))
            layer.paste(ov_scaled, ((W - nw) // 2 + dx_float, (H - nh) // 2 + y_off), ov_scaled)
            bg_pil = Image.alpha_composite(bg_pil, layer)

        writer.write(cv2.cvtColor(np.array(bg_pil.convert("RGB")), cv2.COLOR_RGB2BGR))

    writer.release()

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_mp4),
        "-i", str(audio_wav),
        "-t", f"{DURATION:.2f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "fade=t=in:st=0:d=0.25,fade=t=out:st=15.55:d=0.45",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=out:st=15.55:d=0.45",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(final_mp4),
    ], check=True)
    raw_mp4.unlink(missing_ok=True)

    subprocess.run(["ffmpeg", "-v", "error", "-i", str(final_mp4), "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(item["cover_t"]), "-i", str(final_mp4), "-frames:v", "1", str(cover_jpg)], check=True)
    reels_booster.generate_story_card(
        cover_path=cover_jpg,
        title=item["song_title"],
        out_path=story_jpg,
        handle="@vynox.lyrics",
        artist=item["artist"],
        lyric=item["story_lyric"],
    )

    queue_data = {
        "title": item["title"],
        "slot_type": item["slot_type"],
        "render_style": "floating_real_video",
        "song_title": item["song_title"],
        "artist": item["artist"],
        "video_path": f"projects/series-dhh-lyric-videos/{item['slug']}/output/film_{item['slug']}.mp4",
        "cover_path": f"projects/series-dhh-lyric-videos/{item['slug']}/output/cover.jpg",
        "duration": DURATION,
        "caption": item["caption"],
        "first_lyric": item["first_lyric"],
    }
    queue_json.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"BATCH PASS: {item['slug']} -> {final_mp4.stat().st_size / (1024*1024):.1f} MB | DECODE_OK")


def main():
    bg_cache = {
        RAIN_CLIP: load_bg_frames(RAIN_CLIP),
        CLOUD_CLIP: load_bg_frames(CLOUD_CLIP),
    }
    for item in BATCH:
        render_item(item, bg_cache)


if __name__ == "__main__":
    main()
