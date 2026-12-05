"""Master Blender 3D human frames with real optical rain, neo-noir grade,
centered Devanagari PIL typography, and pure Batman Sajan Sajan (Slowed + Reverb) audio.
"""
import math
import subprocess
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

STUDIO = Path(__file__).resolve().parent
REPO = STUDIO.parents[1]
FRAMES_DIR = STUDIO / "frames"
OUT_DIR = REPO / "projects" / "series-3d-lyric-videos" / "01-sajan-sajan-3d" / "output"
VERIFY_DIR = REPO / "projects" / "series-3d-lyric-videos" / "01-sajan-sajan-3d" / "verify"
AUDIO_SRC = REPO / "projects" / "batman-realistic-edit" / "output" / "The_Batman_Realistic_Sajan_Sajan_Reel.mp4"
FINAL_MP4 = OUT_DIR / "film_sajan_sajan_3d.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"

FONT_PATH = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
FPS = 24
W, H = 1080, 1920

# Match exact 22.00s slice (6.50s .. 28.50s of Batman Sajan Sajan reel):
#   0.0s .. 9.1s  -> Scene 1: Midnight wet boulevard walk ("सजन" -> "हूँ तेरे साथ")
#   9.1s .. 15.0s -> Scene 2: Noir corridor drop ("साजन साजन" hits right at 9.1s drop!)
#  15.0s .. 22.0s -> Scene 3: Rain-drenched sprint + Ferrari ("तुझको पुकारे आजा")
AUDIO_OFFSET = 6.50
LYRICS = [
    (0.4, 4.1, "सजन", 118),
    (4.6, 8.8, "हूँ तेरे साथ", 104),
    (9.3, 14.6, "साजन साजन", 118),
    (15.2, 21.3, "तुझको पुकारे आजा", 92),
]


def render_lyric_rgba(text: str, size: int) -> np.ndarray:
    font = ImageFont.truetype(FONT_PATH, size)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (W - tw) // 2
    y = int(H * 0.72) - th // 2  # Crisp lower-third hero zone so face & chest stay unobstructed

    # Soft dark drop-shadow halo for sharp readability over wet asphalt highlights
    for ox in (-5, -3, 0, 3, 5):
        for oy in (-5, -3, 0, 3, 5):
            if ox == 0 and oy == 0:
                continue
            draw.text((x + ox, y + oy), text, font=font, fill=(0, 0, 0, 210))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return np.array(img)


def add_rain_and_grade(frame: np.ndarray, idx: int, outdoor: bool) -> np.ndarray:
    img = frame.copy()
    if outdoor:
        rng = np.random.default_rng(5000 + idx)
        overlay = np.zeros_like(img)
        xs = rng.integers(0, W, size=90)
        ys = rng.integers(0, H, size=90)
        lens = rng.integers(22, 48, size=90)
        for x, y, ln in zip(xs, ys, lens):
            cv2.line(overlay, (int(x), int(y)), (int(x - ln * 0.14), int(y + ln)), (215, 230, 255), 1, cv2.LINE_AA)
        img = cv2.addWeighted(img, 1.0, overlay, 0.20, 0)
    return img


def composite_text(bgr: np.ndarray, rgba: np.ndarray, alpha_scale: float) -> np.ndarray:
    a = (rgba[..., 3].astype(np.float32) / 255.0) * alpha_scale
    if np.max(a) <= 0.005:
        return bgr
    rgb = rgba[..., :3][:, :, ::-1].astype(np.float32)
    out = bgr.astype(np.float32) * (1.0 - a[..., None]) + rgb * a[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STUDIO / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    overlays = [(s, e, render_lyric_rgba(txt, sz)) for (s, e, txt, sz) in LYRICS]
    specs = [("s1", 1, 218, True), ("s2", 219, 360, False), ("s3", 361, 528, True)]

    raw_mp4 = tmp / "video_graded.mp4"
    writer = cv2.VideoWriter(str(raw_mp4), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))

    global_f = 0
    for prefix, sf, ef, outdoor in specs:
        for f in range(sf, ef + 1):
            p = FRAMES_DIR / f"{prefix}_{f:04d}.png"
            img = cv2.imread(str(p))
            if img is None:
                raise FileNotFoundError(f"Missing rendered Blender frame: {p}")
            img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
            img = add_rain_and_grade(img, f, outdoor=outdoor)

            t = global_f / FPS
            for ls, le, rgba in overlays:
                if ls <= t <= le:
                    fade_in = min((t - ls) / 0.35, 1.0)
                    fade_out = min((le - t) / 0.35, 1.0)
                    img = composite_text(img, rgba, max(0.0, min(fade_in, fade_out)))
                    break

            # Subtle fade-in at 0s and fade-out at 22s
            if t < 0.5:
                img = np.clip(img.astype(np.float32) * (t / 0.5), 0, 255).astype(np.uint8)
            elif t > 21.3:
                img = np.clip(img.astype(np.float32) * max(0.0, (22.0 - t) / 0.7), 0, 255).astype(np.uint8)

            writer.write(img)
            global_f += 1

    writer.release()
    total_dur = global_f / FPS

    audio_wav = tmp / "sajan_22s.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", f"{AUDIO_OFFSET:.2f}", "-t", f"{total_dur:.2f}",
            "-i", str(AUDIO_SRC), "-vn", "-ar", "48000", "-ac", "2",
            "-af", f"afade=t=in:st=0:d=0.5,afade=t=out:st={total_dur - 0.8:.2f}:d=0.8",
            str(audio_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_mp4), "-i", str(audio_wav),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total_dur:.2f}", "-movflags", "+faststart",
            str(FINAL_MP4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    subprocess.run(
        ["ffmpeg", "-y", "-ss", "12.0", "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "2", str(COVER_JPG)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for t in (2.5, 6.5, 11.8, 17.5):
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "2", str(VERIFY_DIR / f"final_{t}.jpg")],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    print(f"MASTERED_3D_LYRIC -> {FINAL_MP4} ({total_dur:.2f}s)")


if __name__ == "__main__":
    main()
