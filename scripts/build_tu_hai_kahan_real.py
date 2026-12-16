#!/usr/bin/env python3
"""
Builds a Floating-Lyric + Real-Video Reel (`Tu Hai Kahan — AUR`):
  - Real-life rainy night city traffic video background cropped cleanly to 1080x1920
  - Moody nocturnal grade + radial vignette
  - Floating glowing kinetic lyrics synced to LRCLIB timestamps
  - Cover + Story Promo Card + queue JSON + DECODE_OK verification
"""

import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
PROJ_DIR = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / "tu-hai-kahan-real"
CLIP_MP4 = Path("/home/pratik/Downloads/225775.mp4")
AUDIO_WAV = PROJ_DIR / "audio" / "clip_raw.wav"
OUT_DIR = PROJ_DIR / "output"
RAW_MP4 = OUT_DIR / "_raw_video.mp4"
FINAL_MP4 = OUT_DIR / "film_tu-hai-kahan-real.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"
STORY_JPG = OUT_DIR / "story_card.jpg"
QUEUE_JSON = REPO_ROOT / "projects" / "queue" / "2026-12-16_01_tu_hai_kahan_real.json"

FONT_BOLD = REPO_ROOT / "assets" / "fonts" / "Poppins-Bold.ttf"
FONT_ITALIC = REPO_ROOT / "assets" / "fonts" / "PlayfairDisplay-Italic.ttf"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import reels_booster  # noqa: E402

FPS = 30
DURATION = 16.0
W, H = 1080, 1920

LYRICS = [
    {"start": 0.30, "end": 3.15, "top": "KE JAB MAIN HAD SE", "main": "AAGE BADH GAYA THA", "gold": False},
    {"start": 3.20, "end": 5.95, "top": "YAANI ZINDAGI KO LE RAHA", "main": "MAZAAQ HI MEIN", "gold": True},
    {"start": 6.00, "end": 8.35, "top": "PHIR MAZAAQ HI MEIN", "main": "MIL GAYA SAB KHAAK HI MEIN", "gold": False},
    {"start": 8.40, "end": 11.85, "top": "CHHOO KAR AAYA MANZILEIN", "main": "TOH TANHA THA MAIN WAAPSI MEIN", "gold": True},
    {"start": 11.90, "end": 14.50, "top": "JAISE PHOOL TODE HONGE", "main": "TUMHEIN JHOLI BHAR KE", "gold": False},
    {"start": 14.55, "end": 16.00, "top": "MAIN WOH PHOOL JO KE", "main": "REH GAYA THA SHAAKH HI MEIN", "gold": True},
]


def extract_rms(wav_path: Path, fps: int, n_frames: int) -> np.ndarray:
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(wav_path),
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
    sm = np.zeros_like(norm)
    cur = 0.0
    for i, v in enumerate(norm):
        cur = cur + (v - cur) * (0.45 if v > cur else 0.15)
        sm[i] = cur
    return sm


def render_lyric_overlay(top_txt: str, main_txt: str, gold: bool, alpha: float, energy: float) -> Image.Image:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if alpha <= 0.02:
        return overlay

    f_top = ImageFont.truetype(str(FONT_ITALIC), 42)
    f_main = ImageFont.truetype(str(FONT_BOLD), 52)

    # Glow layer
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    glow_col = (255, 195, 110, int(115 * alpha * (0.7 + 0.5 * energy))) if gold else (180, 215, 255, int(105 * alpha * (0.7 + 0.5 * energy)))
    gd.text((W // 2, 845), top_txt, font=f_top, fill=glow_col, anchor="mm")
    gd.text((W // 2, 925), main_txt, font=f_main, fill=glow_col, anchor="mm")
    glow = glow.filter(ImageFilter.GaussianBlur(radius=14))
    overlay = Image.alpha_composite(overlay, glow)

    # Crisp foreground text with soft shadow
    draw = ImageDraw.Draw(overlay)
    sh_col = (0, 0, 0, int(190 * alpha))
    top_col = (232, 238, 248, int(240 * alpha))
    main_col = (255, 212, 138, int(255 * alpha)) if gold else (255, 255, 255, int(255 * alpha))

    draw.text((W // 2 + 2, 848), top_txt, font=f_top, fill=sh_col, anchor="mm")
    draw.text((W // 2, 845), top_txt, font=f_top, fill=top_col, anchor="mm")
    draw.text((W // 2 + 3, 928), main_txt, font=f_main, fill=sh_col, anchor="mm")
    draw.text((W // 2, 925), main_txt, font=f_main, fill=main_col, anchor="mm")
    return overlay


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_frames = int(round(FPS * DURATION))
    rms = extract_rms(AUDIO_WAV, FPS, total_frames)

    cap = cv2.VideoCapture(str(CLIP_MP4))
    src_frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        # Center-crop 9:16 from 1280x720 -> 405x720, then scale to 1080x1920
        sh, sw = fr.shape[:2]
        cw = int(round(sh * 9 / 16))
        x0 = (sw - cw) // 2
        crop = fr[:, x0:x0 + cw]
        src_frames.append(cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4))
    cap.release()
    if not src_frames:
        raise RuntimeError(f"No frames read from {CLIP_MP4}")

    # Vignette mask
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.5)
    dy = (yy - H * 0.5) / (H * 0.5)
    vig = (1.0 - 0.30 * np.clip(dx * dx + dy * dy, 0.0, 1.3))[:, :, None]

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(RAW_MP4), fourcc, FPS, (W, H))

    for f_idx in range(total_frames):
        t = f_idx / FPS
        e = float(rms[f_idx])
        # Seamless ping-pong / loop over real clip frames + subtle forward POV push
        n_src = len(src_frames)
        idx = f_idx % (2 * n_src - 2)
        if idx >= n_src:
            idx = 2 * n_src - 2 - idx
        raw_bg = src_frames[idx]
        pov_zoom = 1.0 + 0.08 * ((t % 4.0) / 4.0)
        cw_bg, ch_bg = int(round(W / pov_zoom)), int(round(H / pov_zoom))
        bx0, by0 = (W - cw_bg) // 2, (H - ch_bg) // 2
        bg_zoomed = cv2.resize(raw_bg[by0:by0 + ch_bg, bx0:bx0 + cw_bg], (W, H), interpolation=cv2.INTER_LINEAR)
        # Moody nocturnal darken + vignette so floating lyrics pop cleanly
        bg = np.clip(bg_zoomed.astype(np.float32) * 0.62 * vig, 0, 255).astype(np.uint8)
        bg_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert("RGBA")

        # Forward-moving depth approach: as current line passes camera, next line emerges ahead
        for lyr in LYRICS:
            s_t, e_t = lyr["start"], lyr["end"]
            # Preview next line 0.45s early in the distance
            if not (s_t - 0.45 <= t <= e_t + 0.20):
                continue
            dur_l = max(0.5, e_t - s_t)
            prog = (t - s_t) / dur_l  # <0 approaching from distance, 0..1 active, >1 passing camera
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

            ov = render_lyric_overlay(lyr["top"], lyr["main"], lyr["gold"], alpha, e)
            nw, nh = max(1, int(round(W * sc))), max(1, int(round(H * sc)))
            ov_scaled = ov.resize((nw, nh), Image.Resampling.BILINEAR)
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dx_float = int(round(math.sin(t * 1.1) * 4.0))
            layer.paste(ov_scaled, ((W - nw) // 2 + dx_float, (H - nh) // 2 + y_off), ov_scaled)
            bg_pil = Image.alpha_composite(bg_pil, layer)

        out_bgr = cv2.cvtColor(np.array(bg_pil.convert("RGB")), cv2.COLOR_RGB2BGR)
        writer.write(out_bgr)

    writer.release()

    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(RAW_MP4),
        "-i", str(AUDIO_WAV),
        "-t", f"{DURATION:.2f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "fade=t=in:st=0:d=0.25,fade=t=out:st=15.55:d=0.45",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=out:st=15.55:d=0.45",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(FINAL_MP4),
    ], check=True)
    RAW_MP4.unlink(missing_ok=True)

    # Verify full decode
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(FINAL_MP4), "-f", "null", "-"], check=True)

    # Cover + Story Card
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "9.8", "-i", str(FINAL_MP4), "-frames:v", "1", str(COVER_JPG)], check=True)
    reels_booster.generate_story_card(
        cover_path=COVER_JPG,
        title="Tu Hai Kahan",
        out_path=STORY_JPG,
        handle="@vynox.lyrics",
        artist="AUR",
        lyric="Chhoo kar aaya manzilein, toh tanha tha main waapsi mein...",
    )

    queue_data = {
        "title": "Tu Hai Kahan — AUR | Floating Lyrics Real-Video Reel",
        "slot_type": "ai_2d_lyric",
        "render_style": "floating_real_video",
        "song_title": "Tu Hai Kahan",
        "artist": "AUR",
        "video_path": "projects/series-dhh-lyric-videos/tu-hai-kahan-real/output/film_tu-hai-kahan-real.mp4",
        "cover_path": "projects/series-dhh-lyric-videos/tu-hai-kahan-real/output/cover.jpg",
        "duration": 16.0,
        "caption": (
            "Chhoo kar aaya manzilein, toh tanha tha main waapsi mein... 🌧️🥀\n\n"
            "Comment RAIN to get this 4K late-night lockscreen in your DM 📲🎧\n"
            "Tag someone you'd send this to at 2 AM 👇\n\n"
            "Visuals: @vynox.lyrics • Tu Hai Kahan — AUR\n"
            "#tuhaikahan #aur #floatinglyrics #nightdrive #rainyday #desihiphop #lyricreels #reelsindia"
        ),
        "first_lyric": "ke jab main had se",
    }
    QUEUE_JSON.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(FINAL_MP4)],
        text=True,
    ))
    print(f"REAL-VIDEO REEL PASS: {FINAL_MP4} | {probe['streams'][0]['width']}x{probe['streams'][0]['height']} | "
          f"dur={float(probe['format']['duration']):.2f}s | size={FINAL_MP4.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
