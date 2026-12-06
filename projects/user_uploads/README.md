# Drop Your Daily 6:30 PM Reel Here (`projects/user_uploads/`)

Simply drop **your `.mp4` or `.mov` video** into this folder before **18:28 IST (6:28 PM)**.

- **Exact Upload Time:** Your video is automatically picked up at `18:28 IST` (prepped with thumbnail & faststart MP4) and uploaded to Instagram **EXACTLY at `18:30:00 IST` (6:30 PM)**.
- **Optional Caption:** Drop a `.txt` file with the **same base filename** (e.g. `my_reel.mp4` + `my_reel.txt`), or run:
  ```bash
  python3 scripts/stage_user_reel.py /path/to/video.mp4 --caption "Your caption here #reels"
  ```
- **No Slot Theft:** The `18:30 IST` slot is **exclusively reserved** for your upload. The 3 daily AI-created lyric reels publish separately at **13:05**, **20:30**, and **22:15 IST**.
- **After Upload:** Processed source files move cleanly to `projects/user_uploads/processed/` so the same video is never uploaded twice.
