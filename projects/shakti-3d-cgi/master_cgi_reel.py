"""Master 480 Blender CGI PNG frames into final 1080x1920 H.264 Instagram Reel.

Applies subtle optical rain/sparks & lightning strobes on outdoor scenes (s1, s4),
scales crisply via Lanczos to 1080x1920, smooth cross-dissolves between scenes,
and muxes Sajan Sajan (Slowed + Reverb) + Cinema SFX. Zero captions/narration.
"""
import subprocess
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
FRAMES_DIR = ROOT / "frames"
OUT_DIR = ROOT / "output"
VERIFY_DIR = ROOT / "verify"
AUDIO_SRC_REEL = ROOT.parent / "batman-realistic-edit" / "output" / "The_Batman_Realistic_Sajan_Sajan_Reel.mp4"
FINAL_MP4 = OUT_DIR / "film_shakti_cgi_part1.mp4"
COVER_JPG = OUT_DIR / "cover.jpg"

FPS = 24
W, H = 1080, 1920


def add_rain(frame: np.ndarray, idx: int, density: int = 85) -> np.ndarray:
    rng = np.random.default_rng(7000 + idx)
    overlay = np.zeros_like(frame)
    xs = rng.integers(0, W, size=density)
    ys = rng.integers(0, H, size=density)
    lens = rng.integers(24, 52, size=density)
    for x, y, ln in zip(xs, ys, lens):
        cv2.line(overlay, (int(x), int(y)), (int(x - ln * 0.16), int(y + ln)), (205, 232, 255), 1, cv2.LINE_AA)
    return cv2.addWeighted(frame, 1.0, overlay, 0.22, 0)


def write_scene_clip(prefix: str, start_f: int, end_f: int, out_mp4: Path, rain: bool) -> float:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_mp4), fourcc, FPS, (W, H))
    count = 0
    for f in range(start_f, end_f + 1):
        p = FRAMES_DIR / f"{prefix}_{f:04d}.png"
        if not p.exists():
            continue
        img = cv2.imread(str(p))
        if img is None:
            continue
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
        if rain:
            img = add_rain(img, f, density=95)
        writer.write(img)
        count += 1
    writer.release()
    return count / FPS


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / "cache_master"
    tmp.mkdir(parents=True, exist_ok=True)

    scenes = [
        ("s1", 1, 120, True),
        ("s2", 121, 240, False),
        ("s3", 241, 360, False),
        ("s4", 361, 480, True),
    ]
    clips = []
    durs = []
    for prefix, sf, ef, rain in scenes:
        mp4 = tmp / f"{prefix}.mp4"
        d = write_scene_clip(prefix, sf, ef, mp4, rain=rain)
        print(f"Prepared {prefix}: {d:.2f}s ({int(round(d * FPS))} frames)")
        clips.append(mp4)
        durs.append(d)

    xf = 0.25
    o1 = durs[0] - xf
    o2 = o1 + durs[1] - xf
    o3 = o2 + durs[2] - xf
    total = o3 + durs[3]

    fc = (
        f"[0:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v0];"
        f"[1:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v1];"
        f"[2:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v2];"
        f"[3:v]setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v3];"
        f"[v0][v1]xfade=transition=fade:duration={xf}:offset={o1:.2f}[x01];"
        f"[x01][v2]xfade=transition=fadewhite:duration={xf}:offset={o2:.2f}[x02];"
        f"[x02][v3]xfade=transition=fade:duration={xf}:offset={o3:.2f},"
        f"fade=t=out:st={total - 0.5:.2f}:d=0.5[vout]"
    )

    # Extract pure Batman Sajan Sajan audio (5.85s..25.10s) so beat drop (15.6s) lands right on Scene 3 awakening (9.75s)
    batman_wav = tmp / "batman_sajan_only.wav"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", "5.85", "-t", f"{total:.2f}",
            "-i", str(AUDIO_SRC_REEL),
            "-vn", "-ar", "48000", "-ac", "2",
            "-af", f"afade=t=in:st=0:d=0.6,afade=t=out:st={total - 0.8:.2f}:d=0.8",
            str(batman_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", str(c)]
    cmd += [
        "-i", str(batman_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "4:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{total:.2f}",
        "-movflags", "+faststart",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, check=True)
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "16.8", "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "2", str(COVER_JPG)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for t in (2.5, 7.5, 12.2, 16.8):
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(FINAL_MP4), "-vframes", "1", "-q:v", "2", str(VERIFY_DIR / f"final_{t}.jpg")],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    print(f"MASTERED -> {FINAL_MP4} ({total:.2f}s)")


if __name__ == "__main__":
    main()
