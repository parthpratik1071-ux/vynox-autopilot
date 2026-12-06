#!/usr/bin/env python3
"""
Automated Daily Reel Dispatcher
Reads the next scheduled video from `projects/queue/`, posts it to Instagram,
and archives the record.
"""

import os
import sys
import json
import shutil
import datetime
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
QUEUE_DIR = BASE_DIR / "projects" / "queue"
ARCHIVE_DIR = BASE_DIR / "projects" / "archive"
LOG_FILE = BASE_DIR / "projects" / "daily_dispatcher.log"

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

if str(BASE_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "scripts"))
import insta_local_post
import duplicate_guard
import youtube_uploader

def log(msg):
    timestamp = datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{timestamp}] {msg}"
    print(formatted)
    with open(LOG_FILE, "a") as f:
        f.write(formatted + "\n")

def parse_dt(dt_str):
    if not dt_str:
        return None
    try:
        return datetime.datetime.fromisoformat(dt_str)
    except Exception:
        return None

def _sync_local_state_to_remote():
    """Commits and pushes queue/archive state after a local dispatch so CI stays synchronized."""
    import subprocess

    targets = ["projects/queue/", "projects/archive/", "projects/daily_dispatcher.log"]
    for extra in ("projects/duplicate_registry.json", "projects/vynox_cockpit.html"):
        if (BASE_DIR / extra).exists():
            targets.append(extra)

    try:
        subprocess.run(["git", "add", *targets], cwd=str(BASE_DIR), check=False, capture_output=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(BASE_DIR), check=False)
        if diff.returncode == 0:
            return
        subprocess.run(
            ["git", "commit", "-m", "chore: auto-sync Reel dispatch state [skip ci]"],
            cwd=str(BASE_DIR),
            check=True,
            capture_output=True,
        )
        subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=str(BASE_DIR), check=False, capture_output=True)
        res = subprocess.run(["git", "push", "origin", "main"], cwd=str(BASE_DIR), check=False, capture_output=True)
        if res.returncode == 0:
            log("☁️ Synced queue and archive state to origin/main.")
        else:
            log("⚠️ Local dispatch committed; git push skipped/failed.")
    except Exception as e:
        log(f"⚠️ Remote state sync skipped: {e}")


def _stage_pending_user_uploads():
    """Auto-stages any user videos dropped in projects/user_uploads/."""
    try:
        import stage_user_reel
        stage_user_reel.scan_and_stage_all()
    except Exception as e:
        log(f"⚠️ User upload scan warning: {e}")


def dispatch_next(force=False, fast_exact=False):
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    # 0. Shared Anti-Ban & Kill-Switch Gatekeeper
    kill_switch = BASE_DIR / "projects" / "KILL_SWITCH"
    if kill_switch.exists():
        log("🚨 KILL_SWITCH active (projects/KILL_SWITCH). Halting reel dispatch to protect account.")
        return False

    cooldown_file = BASE_DIR / "projects" / "booster_cooldown.json"
    if not force and cooldown_file.exists():
        try:
            with open(cooldown_file, "r", encoding="utf-8") as f:
                cd_data = json.load(f)
            if cd_data.get("active") and cd_data.get("cooldown_until"):
                cd_until = datetime.datetime.fromisoformat(cd_data["cooldown_until"])
                if cd_until.tzinfo is None:
                    cd_until = cd_until.replace(tzinfo=IST)
                if datetime.datetime.now(IST) < cd_until:
                    log(f"🛡️ BAN-SHIELD ACTIVE until {cd_until.strftime('%Y-%m-%d %H:%M IST')} ({cd_data.get('reason', 'Cooldown')}). Preserving queue.")
                    return False
        except Exception:
            pass

    # 1. Synchronize with remote repository (skipped on exact 18:30 fast path since 18:28 prep synced)
    if not fast_exact:
        try:
            import subprocess
            subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=str(BASE_DIR), capture_output=True, timeout=15)
        except Exception as e:
            log(f"⚠️ Git sync skipped: {e}")

    is_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    if not is_ci:
        _stage_pending_user_uploads()

    now = datetime.datetime.now(IST)
    today_str = now.date().isoformat()

    queue_files = sorted(list(QUEUE_DIR.glob("*.json")))
    if not queue_files:
        log("⚠️ No queued Reels found in projects/queue/! Queue is empty.")
        return True

    # 2. Pre-Flight Authentication Health Check before touching queue
    auth_ok, auth_code, client_or_err = insta_local_post.check_auth_health()
    if not auth_ok:
        log(f"⏸️ AUTHENTICATION HEALTH CHECK FAILED: {auth_code}")
        log(f"   Reason: {client_or_err}")
        log(f"🛡️ PRESERVING QUEUE: All {len(queue_files)} queued Reels remain staged untouched (Next: {queue_files[0].name}).")

        insta_local_post.write_auth_status(
            status="PAUSED_AUTH_REQUIRED",
            code=auth_code,
            detail=f"{client_or_err} (Queue preserved: {len(queue_files)} reels waiting)",
        )

        step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if step_summary:
            try:
                with open(step_summary, "a", encoding="utf-8") as f:
                    f.write("\n### ⚠️ Vynox Autopilot: Instagram Authentication Required\n\n")
                    f.write(f"- **Issue:** `{auth_code}`\n")
                    f.write(f"- **Detail:** {client_or_err}\n")
                    f.write(f"- **Queue Status:** 🛡️ **Preserved** ({len(queue_files)} Reels waiting, next: `{queue_files[0].name}`)\n")
                    f.write("- **Publishing:** Automatically paused until fresh authentication is provided.\n\n")
                    f.write("#### Quick Resolution Steps:\n")
                    f.write("1. On your trusted local machine, run:\n")
                    f.write("   ```bash\n   python3 scripts/vynox_update_bio_and_dispatch.py --bio-only\n   ```\n")
                    f.write("2. Copy the exported session into GitHub Repository Secret **`INSTA_SESSION_JSON`**.\n")
                    f.write("3. The queue will automatically resume publishing on the very next scheduled slot!\n")
            except Exception:
                pass

        try:
            from emergency_alerter import EmergencyAlerter
            alerter = EmergencyAlerter()
            if alerter.bot_token or alerter.webhook_url:
                alerter.send_alert(
                    "vynox_autopilot",
                    f"Auth Required: {auth_code}",
                    f"Session expired in GitHub Actions. 🛡️ Queue preserved ({len(queue_files)} reels waiting)."
                )
        except Exception:
            pass

        if not is_ci:
            _sync_local_state_to_remote()
        return False

    cl = client_or_err

    # Classify queued items by lane: user_upload (18:30 exact) vs ai_2d_lyric (old 2D AEP) vs ai_3d_lyric (3D Dual-Engine)
    user_queue = []
    ai_2d_queue = []
    ai_3d_queue = []
    ai_queue = []
    for qf in queue_files:
        try:
            qd = json.loads(qf.read_text(encoding="utf-8"))
        except Exception:
            qd = {}
        st = qd.get("slot_type", "ai_3d_lyric")
        if st == "user_upload":
            user_queue.append(qf)
        else:
            ai_queue.append(qf)
            if st == "ai_2d_lyric" or qd.get("render_style") == "2d_aep":
                ai_2d_queue.append(qf)
            else:
                ai_3d_queue.append(qf)

    active_slot_idx = None
    active_slot_type = "user_upload" if (force and user_queue) else "ai_lyric"
    today_posts = []

    if not force:
        # Check valid posts published today (ignoring deleted posts)
        for p in ARCHIVE_DIR.glob(f"{today_str}*.json"):
            try:
                with open(p, "r") as f:
                    data = json.load(f)
                if data.get("status") != "deleted_from_instagram":
                    today_posts.append(data)
            except Exception:
                pass

        # 4 Daily Safe Spaced Slots (>= 60m cooldown enforced below), contiguous AI catchup:
        #   Slot 1 (12:30 - 15:00 IST): Old 2D Sunset Lyric (fallback 3D)
        #   Slot 2 (18:28 - 20:00 IST): User's Own Video ONLY (18:30 Exact locally)
        #   Slot 3 (20:01 - 21:44 IST): 3D Dual-Engine Lyric (fallback 2D)
        #   Slot 4 (21:45 - 23:50 IST): Balanced 2D/3D AI Lyric (auto-balances today's mix)
        mins_now = now.hour * 60 + now.minute
        slots = [
            (12 * 60 + 30, 15 * 60 + 0, "Afternoon Scroll Break (2D Lyric #1)", "ai_lyric"),
            (18 * 60 + 28, 20 * 60 + 0, "Your Evening Prime Drop (6:30 PM Exact)", "user_upload"),
            (20 * 60 + 1, 21 * 60 + 44, "Night Prime Scroll (3D Lyric #2)", "ai_lyric"),
            (21 * 60 + 45, 23 * 60 + 50, "Late-Night Peak (2D/3D Lyric #3)", "ai_lyric"),
        ]
        active_slot = None
        for idx, (s_start, s_end, s_name, s_type) in enumerate(slots):
            if s_start <= mins_now <= s_end:
                active_slot = (idx, s_start, s_end, s_name, s_type)
                break

        if active_slot is not None:
            idx, s_start, s_end, s_name, s_type = active_slot
            active_slot_idx = idx + 1
            active_slot_type = s_type
            if len(today_posts) >= 4:
                log(f"✅ Daily 4/4 safe cap reached ({today_str}). Protecting account health.")
                return True
            already_posted = any(
                (p.get("slot_index") == active_slot_idx)
                or (
                    parse_dt(p.get("published_at"))
                    and s_start <= (parse_dt(p.get("published_at")).hour * 60 + parse_dt(p.get("published_at")).minute) <= s_end
                )
                for p in today_posts
            )
            # In Slot 4 (21:45-23:50), if Slot 3 never ran today (e.g. PC was off), allow catchup up to daily AI cap (3 AI / 4 total)
            ai_posted_today = sum(1 for p in today_posts if p.get("slot_type", "ai_lyric") != "user_upload")
            if already_posted and not (active_slot_idx == 4 and ai_posted_today < 3 and ai_queue):
                next_name = slots[idx + 1][2] if idx + 1 < len(slots) else "Tomorrow Afternoon"
                log(f"✅ {s_name} already published today ({today_str}). Next slot: {next_name} ({len(today_posts)}/4 daily).")
                return True
            if active_slot_type == "ai_lyric" and ai_posted_today >= 3:
                log(f"✅ All 3 AI lyric slots already published today ({today_str}); reserving Slot 2 for user uploads.")
                return True
            log(f"🎯 Slot {active_slot_idx}/4 ({s_name}) active ({now.strftime('%H:%M')} IST). Proceeding...")
        else:
            sched_str = " | ".join(
                f"S{i+1}({t[:2].upper()}): {s//60:02d}:{s%60:02d}–{e//60:02d}:{e%60:02d} IST"
                for i, (s, e, _, t) in enumerate(slots)
            )
            log(
                f"⏳ Current time ({now.strftime('%H:%M')} IST) is outside 4 daily publishing windows "
                f"({sched_str}). Aborting off-hours dispatch."
            )
            return False

        if active_slot_type == "user_upload" and not user_queue:
            log("⏸️ Slot 2 (18:30 IST) is reserved for YOUR video, and projects/user_uploads/ is empty. AI lyric reels stay untouched for Slots 1/3/4.")
            return True
        if active_slot_type == "ai_lyric" and not ai_queue:
            log(f"⏸️ Slot {active_slot_idx} is an AI lyric slot, and no AI lyric reels are queued (preserving user upload for 18:30 IST).")
            return True

    # -------------------------------------------------------------
    # ZERO-SUSPENSION BAN-SHIELD: Minimum 60-Minute Spacing Guard
    # -------------------------------------------------------------
    recent_archives = sorted(ARCHIVE_DIR.glob("*.json"), key=os.path.getmtime, reverse=True)
    if recent_archives:
        try:
            with open(recent_archives[0], "r") as f:
                last_record = json.load(f)
            last_pub_str = last_record.get("published_at")
            if last_pub_str:
                last_pub_dt = parse_dt(last_pub_str)
                if last_pub_dt:
                    diff_mins = (now - last_pub_dt).total_seconds() / 60.0
                    MIN_SAFE_MINUTES = 60
                    if 0 <= diff_mins < MIN_SAFE_MINUTES:
                        remaining = int(MIN_SAFE_MINUTES - diff_mins)
                        log(
                            f"🛡️ ZERO-SUSPENSION BAN-SHIELD ACTIVE: Safe cooldown enforced to protect @vynox_00000. "
                            f"Last Reel was posted {int(diff_mins)} min ago ({last_record.get('title', 'Unknown')}). "
                            f"Please wait {remaining} more minutes before dispatching another Reel."
                        )
                        return False
        except Exception as e:
            pass

    if active_slot_type == "user_upload" and user_queue:
        next_file = user_queue[0]
    elif active_slot_idx == 1:
        next_file = ai_2d_queue[0] if ai_2d_queue else (ai_queue[0] if ai_queue else queue_files[0])
    elif active_slot_idx == 3:
        next_file = ai_3d_queue[0] if ai_3d_queue else (ai_queue[0] if ai_queue else queue_files[0])
    elif active_slot_idx == 4:
        c2d = sum(1 for p in today_posts if p.get("slot_type") == "ai_2d_lyric" or p.get("render_style") == "2d_aep")
        c3d = sum(1 for p in today_posts if p.get("slot_type") in ("ai_3d_lyric", "ai_lyric") or p.get("render_style") == "3d_dual")
        if c2d < c3d and ai_2d_queue:
            next_file = ai_2d_queue[0]
        elif ai_3d_queue:
            next_file = ai_3d_queue[0]
        else:
            next_file = ai_queue[0] if ai_queue else queue_files[0]
    else:
        next_file = ai_queue[0] if ai_queue else queue_files[0]
    log(f"📦 Processing queue item ({active_slot_type}): {next_file.name}")

    with open(next_file, "r") as f:
        data = json.load(f)

    def resolve_path(p):
        if not p:
            return None
        po = Path(p)
        if po.is_absolute() and po.exists():
            return po
        # Check relative to BASE_DIR or strip local prefix
        p_str = str(p).split("stickman-video-director/")[-1]
        cand = BASE_DIR / p_str
        if cand.exists():
            return cand
        return po

    video_path = resolve_path(data.get("video_path"))
    cover_path = resolve_path(data.get("cover_path"))
    caption = data.get("caption", "")

    if not video_path or not video_path.exists():
        log(f"❌ Video file does not exist: {video_path}")
        raise FileNotFoundError(f"Video file does not exist: {video_path}")

    log(f"🎬 Uploading video: {video_path}")

    # Zero-Repeat Check: Never re-publish an already posted video or caption headline
    is_dup, dup_reason = duplicate_guard.is_duplicate_video(video_path, caption)
    if is_dup and not force:
        log(f"🛑 ZERO-REPEAT GUARD: {dup_reason}. Skipping upload to prevent duplicate post.")
        archive_dest = ARCHIVE_DIR / f"{now.date().isoformat()}_{next_file.name}"
        with open(archive_dest, "w") as f:
            data["status"] = "skipped_duplicate"
            data["reason"] = dup_reason
            json.dump(data, f, indent=2)
        next_file.unlink()
        return True

    if cl is None:
        cl = insta_local_post.get_client()

    # Safety duplicate guard: Check if identical caption was already posted in latest medias
    if not force:
        try:
            recent_medias = cl.user_medias(cl.user_id, amount=10)
            first_sentence = caption.split('\n')[0].strip()
            for rm in recent_medias:
                rm_cap = (rm.caption_text or '').strip()
                if first_sentence and first_sentence in rm_cap:
                    log(f"⚠️ Live Instagram duplicate detected: '{first_sentence[:40]}...' already exists as https://www.instagram.com/reel/{rm.code}/. Skipping upload.")
                    # Archive and remove from queue to avoid repeated triggers
                    archive_dest = ARCHIVE_DIR / f"{now.date().isoformat()}_{next_file.name}"
                    with open(archive_dest, "w") as f:
                        data["status"] = "skipped_duplicate"
                        data["duplicate_of"] = f"https://www.instagram.com/reel/{rm.code}/"
                        json.dump(data, f, indent=2)
                    next_file.unlink()
                    return True
        except Exception as e:
            log(f"⚠️ Duplicate check warning: {e}")

    # Determine music query for official Instagram audio indexing
    music_query = data.get("song_title") or data.get("title") or ""
    if not music_query and " - " in data.get("title", ""):
        music_query = data.get("title", "").split(" - ")[-1]

    try:
        media = insta_local_post.upload_reel(
            cl,
            video_path=video_path,
            caption=caption,
            thumbnail_path=cover_path,
            music_query=music_query
        )
    except Exception as up_err:
        if insta_local_post.is_restriction_error(up_err):
            cd_until = datetime.datetime.now(IST) + datetime.timedelta(hours=48)
            cd_path = BASE_DIR / "projects" / "booster_cooldown.json"
            cd_path.write_text(json.dumps({
                "active": True,
                "activated_at": datetime.datetime.now(IST).isoformat(),
                "cooldown_until": cd_until.isoformat(),
                "reason": f"Upload restriction: {up_err}",
            }, indent=2))
            log(f"🛡️ BAN-SHIELD TRIPPED (48h) on upload restriction: {up_err}")
        raise

    reel_url = f"https://www.instagram.com/reel/{media.code}/"
    log(f"✅ Reel posted successfully: {reel_url}")

    data["published_at"] = datetime.datetime.now(IST).isoformat()
    data["reel_url"] = reel_url
    data["media_id"] = media.pk
    if active_slot_idx is not None:
        data["slot_index"] = active_slot_idx
    data.setdefault("slot_type", active_slot_type)

    # Companion Instagram Story Promo Card Dispatch (First 60-Minute Velocity Booster)
    try:
        import reels_booster
        log(f"🎨 Rendering high-aesthetic glassmorphic Story Promo Card for '{data.get('title', '')}'...")
        first_lyric = caption.split('\n')[0].strip() if caption else ""
        story_card_path = reels_booster.generate_story_card(
            cover_path=cover_path,
            title=data.get("song_title") or data.get("title", ""),
            artist=data.get("artist", ""),
            lyric=first_lyric,
            handle="@vynox_00000"
        )

        if story_card_path and story_card_path.exists():
            log(f"📸 Publishing companion Story Promo Card ({story_card_path.name}) to Instagram Stories...")
            story_res = insta_local_post.upload_story(cl, story_card_path)
            data["story_published"] = True
            data["story_media_id"] = str(getattr(story_res, "pk", ""))
            log(f"✅ Story Promo Card live on Instagram Stories! (ID: {data['story_media_id']})")
        else:
            log("ℹ️ Story Promo Card skipped (no cover image or card available).")
    except Exception as story_err:
        log(f"⚠️ Story Promo Card dispatch warning: {story_err}")

    # Optional cross-post to YouTube Shorts if credentials are configured
    try:
        if data.get("youtube_short_url"):
            log(f"ℹ️ YouTube Short already published: {data['youtube_short_url']}")
        else:
            yt_ok, yt_code, yt_info = youtube_uploader.check_auth_health()
            if yt_ok:
                log(f"📺 Cross-posting to YouTube Shorts ({yt_info})...")
                yt_res = youtube_uploader.upload_short(
                    video_path=video_path,
                    title=data.get("title", ""),
                    song_title=data.get("song_title", ""),
                    artist=data.get("artist", ""),
                    description=caption,
                    privacy_status="public",
                )
                data["youtube_short_id"] = yt_res.get("id")
                data["youtube_short_url"] = f"https://youtube.com/shorts/{yt_res.get('id')}"
                log(f"✅ YouTube Short published: {data['youtube_short_url']}")
            else:
                log(f"ℹ️ YouTube Shorts cross-posting skipped ({yt_code})")
    except Exception as yt_err:
        log(f"⚠️ YouTube cross-posting warning: {yt_err}")

    # Move to archive
    archive_dest = ARCHIVE_DIR / f"{now.date().isoformat()}_{next_file.name}"
    with open(archive_dest, "w") as f:
        json.dump(data, f, indent=2)

    duplicate_guard.register_video(
        title=data.get("title", ""),
        video_path=video_path,
        caption=caption,
        status="published_to_instagram"
    )
    next_file.unlink()
    insta_local_post.write_auth_status("HEALTHY", auth_code, f"Published {media.code} successfully")

    log(f"📁 Archived record to: {archive_dest.name}")
    remaining = len(list(QUEUE_DIR.glob("*.json")))
    log(f"📊 Remaining queued items: {remaining}")
    if not is_ci:
        _sync_local_state_to_remote()
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vynox Daily Reel Dispatcher (4/Day: 3 AI + 1 User at 18:30 Exact)")
    parser.add_argument("--force", action="store_true", help="Force dispatch regardless of time or today's quota")
    parser.add_argument("--fast-exact", action="store_true", help="Skip pre-dispatch git pull for sub-second 18:30 exact firing")
    args = parser.parse_args()

    try:
        dispatch_next(force=args.force, fast_exact=args.fast_exact)
    except Exception as e:
        log(f"💥 Error during daily dispatch: {e}")
        sys.exit(1)
