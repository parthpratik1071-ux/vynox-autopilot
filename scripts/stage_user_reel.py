#!/usr/bin/env python3
"""
User Upload Drop-Box & Stager (`projects/user_uploads/` -> `projects/queue/`).

Automatically discovers user-supplied Reels dropped into `projects/user_uploads/`,
validates/normalizes them for Instagram (`mp4`, `yuv420p`, `+faststart`), extracts
a thumbnail frame, and enqueues them with `"slot_type": "user_upload"` so the
daily `18:30 IST` (6:30 PM exact) slot always picks up the user's video without
ever being stolen by AI-generated reels.
"""

import argparse
import datetime
import json
import re
import shutil
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "projects" / "user_uploads"
PROCESSED_DIR = UPLOADS_DIR / "processed"
STAGED_MEDIA_DIR = UPLOADS_DIR / "staged"
QUEUE_DIR = BASE_DIR / "projects" / "queue"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv"}


def _ffmpeg_bin(name: str) -> str:
    local = Path.home() / ".local" / "bin" / name
    return str(local) if local.exists() else name


def _slugify(name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", name.lower()).strip("_")
    return clean or "user_reel"


def _probe_video(path: Path) -> dict:
    res = subprocess.run(
        [
            _ffmpeg_bin("ffprobe"),
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,codec_name,pix_fmt,width,height",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)


def stage_video_file(src_video: Path, caption_override: str = "", title_override: str = "", cover_override: Path | None = None) -> Path:
    """Normalizes a user video file and creates a `user_upload` queue entry."""
    if not src_video.exists():
        raise FileNotFoundError(f"User video not found: {src_video}")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    STAGED_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)

    today = datetime.datetime.now(IST).date().isoformat()
    stamp = datetime.datetime.now(IST).strftime("%H%M%S")
    slug = _slugify(src_video.stem)
    staged_mp4 = STAGED_MEDIA_DIR / f"{today}_{stamp}_{slug}.mp4"
    staged_cover = STAGED_MEDIA_DIR / f"{today}_{stamp}_{slug}_cover.jpg"

    info = _probe_video(src_video)
    streams = info.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not v_stream:
        raise ValueError(f"No video stream detected in {src_video}")
    duration = float(info.get("format", {}).get("duration", 0.0) or 0.0)

    is_ig_ready = (
        src_video.suffix.lower() == ".mp4"
        and v_stream.get("codec_name") == "h264"
        and v_stream.get("pix_fmt") == "yuv420p"
    )
    ffmpeg = _ffmpeg_bin("ffmpeg")

    if is_ig_ready:
        # Remux with +faststart without re-encoding user's quality
        subprocess.run(
            [ffmpeg, "-y", "-i", str(src_video), "-c", "copy", "-movflags", "+faststart", str(staged_mp4)],
            check=True,
            capture_output=True,
        )
    else:
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(src_video),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(staged_mp4),
            ],
            check=True,
            capture_output=True,
        )

    # Check explicit cover, matching sidecar cover, or generic dropbox cover image
    sidecar_cover = cover_override if (cover_override and cover_override.exists()) else next(
        (src_video.with_suffix(ext) for ext in (".jpg", ".jpeg", ".png") if src_video.with_suffix(ext).exists()),
        None,
    )
    if not sidecar_cover:
        sidecar_cover = next(
            (UPLOADS_DIR / n for n in ("cover image.jpg", "cover image.png", "cover.jpg", "cover.png", "thumbnail.jpg") if (UPLOADS_DIR / n).exists()),
            None,
        )
    if sidecar_cover:
        shutil.copy2(sidecar_cover, staged_cover)
    else:
        snap_t = round(min(max(0.5, duration * 0.2), max(0.5, duration - 0.5)), 2)
        subprocess.run(
            [ffmpeg, "-y", "-ss", str(snap_t), "-i", str(staged_mp4), "-vframes", "1", "-q:v", "2", str(staged_cover)],
            check=True,
            capture_output=True,
        )

    # Read optional matching .txt caption
    caption = caption_override.strip()
    txt_sidecar = src_video.with_suffix(".txt")
    if not caption and txt_sidecar.exists():
        caption = txt_sidecar.read_text(encoding="utf-8").strip()
    if not caption:
        pretty = src_video.stem.replace("_", " ").replace("-", " ").strip()
        caption = f"{pretty}\n\n#reels #reelsindia #aesthetic #viralreels #trending"

    title = title_override.strip() or src_video.stem.replace("_", " ").replace("-", " ").strip()

    # Use user_00.. sorting key if staging multiple user videos ahead of time
    existing_user = sorted(QUEUE_DIR.glob(f"{today}_00_user_*.json"))
    seq = len(existing_user) + 1
    q_path = QUEUE_DIR / f"{today}_00_user_{seq:02d}_{slug}.json"
    payload = {
        "title": title,
        "slot_type": "user_upload",
        "source": "user_dropbox",
        "video_path": str(staged_mp4.relative_to(BASE_DIR)),
        "cover_path": str(staged_cover.relative_to(BASE_DIR)),
        "duration": round(duration, 2),
        "caption": caption,
    }
    q_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Archive original source files out of dropbox root so they aren't re-staged next run
    if src_video.parent.resolve() == UPLOADS_DIR.resolve():
        dest = PROCESSED_DIR / f"{today}_{stamp}_{src_video.name}"
        shutil.move(str(src_video), str(dest))
        if txt_sidecar.exists():
            shutil.move(str(txt_sidecar), str(PROCESSED_DIR / f"{today}_{stamp}_{txt_sidecar.name}"))
    if sidecar_cover and sidecar_cover.exists() and sidecar_cover.parent.resolve() == UPLOADS_DIR.resolve():
        shutil.move(str(sidecar_cover), str(PROCESSED_DIR / f"{today}_{stamp}_{sidecar_cover.name}"))

    size_mb = staged_mp4.stat().st_size / (1024 * 1024)
    if size_mb > 95:
        print(f"⚠️ Note: {staged_mp4.name} is {size_mb:.1f} MB (>95 MB); staged for local 18:30 upload without GitHub push.")
    print(f"✅ Staged user Reel for 18:30 IST exact slot -> {q_path.name} ({size_mb:.1f} MB, {duration:.1f}s)")
    return q_path


def scan_and_stage_all() -> list[Path]:
    """Scans `projects/user_uploads/` for dropped user videos and stages them."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    staged = []
    candidates = sorted(
        p for p in UPLOADS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS and not p.name.startswith(".")
    )
    for vid in candidates:
        try:
            staged.append(stage_video_file(vid))
        except Exception as e:
            print(f"❌ Failed to stage user upload '{vid.name}': {e}")
    return staged


def main():
    parser = argparse.ArgumentParser(description="Stage user-supplied Reels for the exact 18:30 IST slot")
    parser.add_argument("video", nargs="?", help="Optional explicit path to a video file to copy & stage")
    parser.add_argument("--caption", default="", help="Optional Instagram caption")
    parser.add_argument("--title", default="", help="Optional display title")
    parser.add_argument("--cover", default="", help="Optional explicit cover image path (.jpg/.png)")
    parser.add_argument("--scan", action="store_true", help="Scan projects/user_uploads/ for dropped files")
    args = parser.parse_args()

    if args.video:
        c_path = Path(args.cover).expanduser().resolve() if args.cover else None
        stage_video_file(
            Path(args.video).expanduser().resolve(),
            caption_override=args.caption,
            title_override=args.title,
            cover_override=c_path,
        )
    else:
        found = scan_and_stage_all()
        if not found:
            print("ℹ️ No new user videos in projects/user_uploads/.")


if __name__ == "__main__":
    main()
