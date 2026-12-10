#!/usr/bin/env python3
"""
NexoraAI Anti-Ban & Human-Like Instagram DM Funnel Engine (@vynox.lyrics)
Replies to ALL non-family fan/creator DMs & Reel shares + Comment-to-DM requests.

Core Design Tenets:
1. 🛡️ STRICT FAMILY & FRIEND SHIELD ("DM all EXCEPT family"):
   - NEVER reacts, likes, or sends automated replies to family members, siblings,
     protected threads (`STRICT_BLACKLIST_THREADS`), `dm_ignored_users.json`,
     surname/family-name markers (`palak`, `paras`, `thakur`), managed accounts
     (`pratikparth_12`, `vynox_00000`), or anyone `@vynox_00000` follows (`following_set`).
   - Every outgoing reply passes through `SentinelGuardianAI.pre_send_audit` AND
     triggers `audit_and_purge_recent_sent` afterward.
2. 🛡️ IRONCLAD ANTI-BAN ARCHITECTURE:
   - Respects `projects/KILL_SWITCH` and shared 48-hour `projects/booster_cooldown.json`.
   - Nighttime Sleep Window: 01:30 AM to 07:00 AM IST (zero automated actions).
   - Rate limit: capped at max 3 DMs & 3 Comment replies per run.
   - Smart Thread Batching: sends AT MOST 1 reply per conversation burst (likes only latest).
   - Unsolicited Cold-Promo Filter: marks spam/cold outreach seen quietly without replying.
   - Human pacing: randomized reading & typing delays + unique anti-spam emoji hash per send.
"""

import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import insta_local_post
from nexora_sentinel_guardian import sentinel_ai

PROJECTS_DIR = BASE_DIR / "projects"
CONFIG_FILE = PROJECTS_DIR / "dm_funnel_config.json"
IGNORED_USERS_FILE = PROJECTS_DIR / "dm_ignored_users.json"
SEEN_MESSAGES_FILE = PROJECTS_DIR / "dm_seen_vynox_00000.json"
PROCESSED_COMMENTS_FILE = PROJECTS_DIR / "comment_funnel_processed.json"
CONTACTED_USERS_FILE = PROJECTS_DIR / "dm_contacted_users.json"
COOLDOWN_FILE = PROJECTS_DIR / "booster_cooldown.json"
KILL_SWITCH_FILE = PROJECTS_DIR / "KILL_SWITCH"
IST = timezone(timedelta(hours=5, minutes=30))

DEFAULT_CONFIG = {
    "version": "2.0.0",
    "account": "vynox.lyrics",
    "links": {
        "wallpaper_link": "https://github.com/parthpratik1071-ux/vynox-autopilot/tree/main/projects/wallpapers",
        "preset_link": "https://github.com/parthpratik1071-ux/vynox-autopilot/blob/main/projects/dm_funnel_config.json",
        "bento_portfolio": "https://www.instagram.com/vynox.lyrics/",
        "music_collab_email": "vynox.creativestudio@gmail.com",
    },
    "keywords": {
        "wallpaper": [
            "wallpaper", "wallpapers", "wp", "wall", "lockscreen",
            "homescreen", "4k photo", "photo chahiye", "wallpaper bhejo",
            "pic chahiye", "image", "photo",
        ],
        "lyrics": [
            "lyrics", "lyric", "lines", "shayari", "text", "send lyrics", "caption",
        ],
        "preset": [
            "preset", "presets", "cc", "color grade", "lut", "luts",
            "capcut", "project file", "settings", "qr code",
        ],
        "music_collab": [
            "collab", "collaboration", "promote", "promotion", "paid promo",
            "audio promote", "song promo", "track feature",
        ],
        "song_inquiry": [
            "song name", "which song", "audio name", "track name",
            "gaana", "gana konsa", "background music", "bgm", "song",
        ],
        "appreciation": [
            "insane", "op", "bawal", "gazab", "mast", "crazy", "fire",
            "love your art", "underrated", "best edit", "hard", "shandar", "superb",
        ],
    },
    "dm_responses": {
        "wallpaper": [
            "Hey! 🖤 Here is the HD 9:16 wallpaper vault from @vynox.lyrics:\n{wallpaper_link}\n\nLet me know which frame you set as your lockscreen 🎧✨",
            "Here you go bro! 🥀 Grab the 9:16 wallpapers from our latest lyric reels right here:\n{wallpaper_link}\n\nMore DHH & Indie drops daily at 8:30 PM IST! 🖤📲",
        ],
        "lyrics": [
            "Here are our synced drops & 9:16 lockscreen frames on @vynox.lyrics 🥀🕯️:\n{wallpaper_link}\n\nDrop the next song you want at 8:30 PM IST! 🎧✨",
        ],
        "preset": [
            "Here is our @vynox.lyrics hub & highlights:\n{bento_portfolio}\n\nAll 2D Sunset + Dark 3D edits drop nightly at 8:30 PM IST 🎬✨ Tag @vynox.lyrics!",
        ],
        "music_collab": [
            "Hey! 🎵 We would love to collaborate! For music placements, audio features, and brand inquiries, email {music_collab_email} or drop the track link right here!",
        ],
        "song_inquiry": [
            "Hey! The track name and artist are credited in the caption and reel audio tag 🎧✨ New reels drop daily at 8:30 PM IST!",
            "Track details are right in the caption and audio tag! 🥀 Glad you liked the vibe!",
        ],
        "appreciation": [
            "Thank you so much! Really means the world 🖤 New DHH & Indie lyric edit dropping tonight at 8:30 PM IST. Stay tuned!",
            "Appreciate the love! 🤍 We put heart and soul into every frame. Stay tuned for tonight's 8:30 PM release!",
        ],
        "casual_reel_reply": [
            "🔥🖤",
            "bro this hits hard 🔥",
            "love this vibe 🎬✨",
            "appreciate you sharing this! 🖤",
        ],
    },
    "comment_replies": [
        "Sent to your DM! 🖤 Check your inbox / requests ✨",
        "Just sent the link to your DMs, enjoy! 🎧📲",
        "Sent over bro! Drop a tag if you use it as your lockscreen 🥀",
        "Check your message requests, sent it your way! 🤍✨",
        "Sent! New DHH/Indie lyric reel drops tonight at 8:30 PM 🖤💫",
    ],
}

# Strict Family & Personal Circle Exclusion (NEVER auto-DM)
FAMILY_AND_FRIEND_TOKENS = {
    "paras_kumar_thakur", "palak", "palak_thakur", "thakur",
    "sarthak", "navneet", "jisan", "jishan", "tiwari", "arpit",
    "sharma", "shadox", "roxit", "rohit", "akap", "akash",
    "pratikparth", "pratikparth_12", "vynox_00000", "vynox.lyrics",
    "35566427576", "16183885323",
}

FAMILY_THREAD_IDS = {
    "340282366841710301244276067887556527788",
}

COLD_SPAM_SIGNALS = [
    "follow me so you don't miss",
    "put on your resume",
    "whats your best email",
    "what's your best email",
    "send the guide over",
    "crypto",
    "forex",
    "dm for promo",
    "cheap followers",
]

RANDOM_EMOJI_POOL = ["🖤✨", "🥀💫", "🎧🌌", "🤍📲", "✨🎬", "🥀🖤", "🤍✨", "🎧✨"]


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return DEFAULT_CONFIG


def load_ignored_users() -> set:
    ignored = set(FAMILY_AND_FRIEND_TOKENS)
    if IGNORED_USERS_FILE.exists():
        try:
            with open(IGNORED_USERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    ignored.update([str(u).lower().strip() for u in data if u])
        except Exception:
            pass
    return ignored


def is_friend_or_family(
    username: str,
    user_id: str = "",
    full_name: str = "",
    thread_id: str = "",
    thread_title: str = "",
    following_set: set | None = None,
) -> bool:
    """
    Returns True if user/thread belongs to family, protected contacts,
    managed accounts, or someone `@vynox_00000` follows.
    Automated replies are strictly FORBIDDEN for them.
    """
    if str(thread_id).strip() in FAMILY_THREAD_IDS:
        return True

    u_clean = (username or "").lower().strip()
    fn_clean = (full_name or "").lower().strip()
    tt_clean = (thread_title or "").lower().strip()
    uid_clean = str(user_id or "").strip()

    ignored = load_ignored_users()

    if uid_clean in ignored:
        return True

    for ign in ignored:
        if ign and (ign in u_clean or ign in fn_clean or ign in tt_clean):
            return True

    if following_set and (u_clean in following_set or uid_clean in following_set):
        return True

    return False


def is_cold_outreach_spam(text: str) -> bool:
    low = (text or "").lower()
    return any(sig in low for sig in COLD_SPAM_SIGNALS)


def is_sleep_window(now_ist: datetime | None = None) -> bool:
    """Zero automated actions during 01:30 AM - 07:00 AM IST."""
    if now_ist is None:
        now_ist = datetime.now(IST)
    mins = now_ist.hour * 60 + now_ist.minute
    return (1 * 60 + 30) <= mins < (7 * 60 + 0)


def is_booster_paused() -> bool:
    if KILL_SWITCH_FILE.exists():
        print("🚨 [KILL-SWITCH] projects/KILL_SWITCH active. Halting DM actions.")
        return True
    if not COOLDOWN_FILE.exists():
        return False
    try:
        with open(COOLDOWN_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not data.get("active"):
            return False
        cooldown_until = datetime.fromisoformat(data["cooldown_until"])
        now = datetime.now(timezone.utc)
        if cooldown_until.tzinfo is None:
            cooldown_until = cooldown_until.replace(tzinfo=IST)
        return now < cooldown_until
    except Exception:
        return False


def trip_ban_shield(reason: str) -> None:
    """Activates 48-hour circuit breaker on any restriction or challenge signal."""
    cooldown_until = datetime.now(IST) + timedelta(hours=48)
    data = {
        "active": True,
        "activated_at": datetime.now(IST).isoformat(),
        "cooldown_until": cooldown_until.isoformat(),
        "reason": reason,
    }
    try:
        COOLDOWN_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(COOLDOWN_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"🛡️ [Ban-Shield] Restriction caught: '{reason}'. Paused until {cooldown_until.strftime('%Y-%m-%d %H:%M IST')}.")
    except Exception as e:
        print(f"⚠️ Failed to write cooldown: {e}")


def load_contacted_history() -> dict:
    if CONTACTED_USERS_FILE.exists():
        try:
            with open(CONTACTED_USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_contacted_history(history: dict) -> None:
    try:
        CONTACTED_USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CONTACTED_USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
    except Exception:
        pass


def was_contacted_recently(user_id: str, cooldown_days: int = 7) -> bool:
    history = load_contacted_history()
    last_contact = history.get(str(user_id))
    if not last_contact:
        return False
    try:
        dt = datetime.fromisoformat(last_contact)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=IST)
        return datetime.now(IST) - dt < timedelta(days=cooldown_days)
    except Exception:
        return False


def record_contacted_user(user_id: str) -> None:
    history = load_contacted_history()
    history[str(user_id)] = datetime.now(IST).isoformat()
    save_contacted_history(history)


def load_seen(path: Path) -> set:
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def save_seen(path: Path, seen_ids: set, max_items: int = 1000):
    recent = list(seen_ids)[-max_items:]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(recent, f, indent=2)
    except Exception as e:
        print(f"⚠️ Could not save seen IDs to {path.name}: {e}")


def match_intent(text: str, keywords_dict: dict) -> str | None:
    if not text:
        return None
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    words = set(cleaned.split())

    for intent, kws in keywords_dict.items():
        for kw in kws:
            kw_clean = kw.lower().strip()
            if " " in kw_clean:
                if kw_clean in cleaned:
                    return intent
            else:
                if kw_clean in words or kw_clean in cleaned:
                    return intent
    return None


def format_response(template: str, links: dict) -> str:
    return template.format(
        wallpaper_link=links.get("wallpaper_link", ""),
        preset_link=links.get("preset_link", ""),
        music_collab_email=links.get("music_collab_email", ""),
        bento_portfolio=links.get("bento_portfolio", ""),
    )


def mutate_message_for_antispam(template: str, links: dict) -> str:
    formatted = format_response(template, links)
    closing_emoji = random.choice(RANDOM_EMOJI_POOL)
    if not formatted.endswith(closing_emoji):
        formatted = f"{formatted.rstrip()} {closing_emoji}"
    return formatted


def get_account_following(cl, user_id: str) -> set:
    try:
        following_dict = cl.user_following(user_id, amount=200)
        res = set()
        for uid, u in following_dict.items():
            res.add(str(uid))
            uname = str(getattr(u, "username", "")).lower().strip()
            if uname:
                res.add(uname)
        return res
    except Exception:
        return set()


def _draft_fan_reply(combined_text: str, is_reel_or_media: bool, config: dict) -> tuple[str | None, str]:
    links = config.get("links", {})
    keywords = config.get("keywords", {})
    responses = config.get("dm_responses", {})

    matched = match_intent(combined_text, keywords)
    if matched and matched in responses:
        tpl = random.choice(responses[matched])
        return mutate_message_for_antispam(tpl, links), f"intent:{matched}"

    if is_reel_or_media and not combined_text.strip():
        tpl = random.choice(responses.get("casual_reel_reply", ["🔥🖤", "love this vibe 🎬✨"]))
        return tpl, "reel_share"

    if len(combined_text.strip()) >= 2:
        tpl = random.choice(responses.get("appreciation", DEFAULT_CONFIG["dm_responses"]["appreciation"]))
        return mutate_message_for_antispam(tpl, links), "fan_general_reply"

    return None, "none"


def process_inbox(cl=None, dry_run=False, max_actions=3, include_requests=True) -> int:
    """
    Sweeps primary inbox + non-family pending requests with strict Family & Friend Shield,
    Sentinel audit, thread burst batching (1 reply per thread), and anti-ban pacing.
    """
    if is_sleep_window() or is_booster_paused():
        return 0

    config = load_config()
    if cl is None:
        cl = insta_local_post.get_client()

    my_user_id = str(cl.user_id)
    my_username = str(getattr(cl, "username", "") or "vynox.lyrics")
    seen_ids = load_seen(SEEN_MESSAGES_FILE)
    following_set = get_account_following(cl, my_user_id)

    print(f"📬 [Inbox-Engine] Scanning DMs for @{my_username} (Strict Family & Friend Shield ACTIVE)...")

    thread_entries = []
    try:
        for t in cl.direct_threads(amount=10):
            thread_entries.append((t, False))
    except Exception as e:
        print(f"⚠️ Error fetching direct_threads: {e}")

    if include_requests:
        try:
            for t in cl.direct_pending_inbox(amount=5):
                thread_entries.append((t, True))
        except Exception as e:
            print(f"⚠️ Error fetching pending inbox: {e}")

    actions = 0
    seen_dirty = False

    for t, is_pending in thread_entries:
        thread_id = str(t.id)
        thread_title = getattr(t, "thread_title", "") or ""
        users_obj = [u for u in (t.users or []) if str(getattr(u, "pk", "") or getattr(u, "id", "")) != my_user_id]
        usernames = [str(getattr(u, "username", "") or "") for u in users_obj]

        # Skip official system threads
        if any(u.lower() in ["meta ai", "instagram"] for u in usernames):
            continue

        # 🛡️ STRICT FAMILY & FRIEND SHIELD
        protected = any(
            is_friend_or_family(
                username=getattr(u, "username", ""),
                user_id=str(getattr(u, "pk", "") or getattr(u, "id", "")),
                full_name=getattr(u, "full_name", ""),
                thread_id=thread_id,
                thread_title=thread_title,
                following_set=following_set,
            )
            for u in users_obj
        ) or is_friend_or_family("", "", "", thread_id=thread_id, thread_title=thread_title, following_set=following_set)

        if protected:
            print(f"   🛡️ [Family/Friend-Shield] Protected & Skipped thread {thread_id} (@{usernames})")
            continue

        try:
            messages = list(getattr(t, "messages", None) or [])
            if not messages:
                messages = cl.direct_messages(thread_id, amount=6)
        except Exception:
            continue

        unprocessed = []
        for m in messages:
            mid = str(m.id)
            sender_id = str(getattr(m, "user_id", ""))
            m_type = str(getattr(m, "item_type", "")).lower()
            if sender_id == my_user_id or mid in seen_ids or "action_log" in m_type or "call" in m_type:
                continue
            unprocessed.append(m)

        if not unprocessed:
            continue

        # Sort oldest -> newest so we process the burst coherently once
        unprocessed.sort(key=lambda m: getattr(m, "timestamp", 0) or 0)
        primary_sender_obj = users_obj[0] if users_obj else None
        sender_id = str(getattr(primary_sender_obj, "pk", "") or getattr(unprocessed[-1], "user_id", ""))
        sender_name = str(getattr(primary_sender_obj, "username", "") or sender_id)

        # Mark all burst messages as seen after checking cooldown/spam
        if was_contacted_recently(sender_id):
            for m in unprocessed:
                seen_ids.add(str(m.id))
                seen_dirty = True
            continue

        combined_text = " ".join(
            (getattr(m, "text", "") or "").strip()
            for m in unprocessed
            if (getattr(m, "text", "") or "").strip()
        )

        # Skip unsolicited cold outreach spam silently
        if combined_text and is_cold_outreach_spam(combined_text):
            print(f"   🧹 [Spam-Filter] Marked cold outreach from @{sender_name} seen without replying.")
            for m in unprocessed:
                seen_ids.add(str(m.id))
                seen_dirty = True
            continue

        latest_msg = unprocessed[-1]
        latest_type = str(getattr(latest_msg, "item_type", "")).lower()
        is_reel_or_media = any(k in latest_type for k in ["clip", "xma_clip", "media_share", "media", "video", "generic_xma"])

        reply_text, intent_label = _draft_fan_reply(combined_text, is_reel_or_media, config)
        if not reply_text:
            for m in unprocessed:
                seen_ids.add(str(m.id))
                seen_dirty = True
            continue

        # 👁️ Sentinel Guardian Pre-Send Gatekeeper
        is_approved, audit_reason = sentinel_ai.pre_send_audit(
            sender_account=my_username,
            recipient_username=sender_name,
            thread_id=thread_id,
            message_text=reply_text,
            item_type="text",
        )
        if not is_approved:
            print(f"   🚫 [Sentinel Blocked] @{sender_name}: {audit_reason}")
            continue

        tag = "REQUEST" if is_pending else "INBOX"
        print(f"\n📩 [{tag}] Fan @{sender_name} ({len(unprocessed)} msg(s)) [{intent_label}]: \"{combined_text[:80]}\"")

        if dry_run:
            print(f"   [DRY-RUN] Would like latest msg {latest_msg.id} and send 1 reply:\n   \"{reply_text}\"")
            actions += 1
        else:
            if is_pending:
                try:
                    cl.direct_pending_approve([int(thread_id)])
                    print(f"   ✅ Approved fan message request from @{sender_name}")
                    time.sleep(random.uniform(2.0, 4.0))
                except Exception as e:
                    print(f"   ⚠️ Could not approve request: {e}")

            delay = random.uniform(8.0, 14.0)
            print(f"   ⏳ [Human-Pacing] Reading ({delay:.1f}s)...")
            time.sleep(delay)
            try:
                cl.direct_message_like(thread_id, latest_msg.id)
                print(f"   ❤️ Liked latest message from @{sender_name}")
            except Exception as e:
                print(f"   ⚠️ Like warning: {e}")
                if insta_local_post.is_restriction_error(e):
                    trip_ban_shield(str(e))
                    break

            typing_delay = random.uniform(6.0, 12.0)
            print(f"   ⏳ [Human-Pacing] Typing ({typing_delay:.1f}s)...")
            time.sleep(typing_delay)
            try:
                cl.direct_send(reply_text, thread_ids=[int(thread_id)])
                record_contacted_user(sender_id)
                for m in unprocessed:
                    seen_ids.add(str(m.id))
                seen_dirty = True
                actions += 1
                print(f"   💬 Sent reply to @{sender_name}: \"{reply_text.splitlines()[0]}\"")
            except Exception as e:
                print(f"   ⚠️ Failed to send DM reply: {e}")
                if insta_local_post.is_restriction_error(e):
                    trip_ban_shield(str(e))
                    break

        if actions >= max_actions:
            print(f"🛑 Reached safe action cap ({max_actions}) for this run.")
            break

    if not dry_run and seen_dirty:
        save_seen(SEEN_MESSAGES_FILE, seen_ids)

    if not dry_run:
        try:
            sentinel_ai.audit_and_purge_recent_sent(cl, my_username, max_threads=10)
        except Exception as e:
            print(f"⚠️ Sentinel post-audit warning: {e}")

    print(f"✅ Inbox sweep complete. Processed {actions} conversation(s).")
    return actions


def sweep_funnel_comments(cl=None, dry_run=False, max_actions=3) -> int:
    """Comment-to-DM with strict family exclusion, pacing, Sentinel audit, and 48-hr Ban-Shield."""
    if is_sleep_window() or is_booster_paused():
        return 0

    config = load_config()
    links = config.get("links", {})
    keywords = config.get("keywords", {})
    dm_templates = config.get("dm_responses", {})
    comment_replies = config.get("comment_replies", DEFAULT_CONFIG["comment_replies"])

    if cl is None:
        cl = insta_local_post.get_client()

    my_user_id = str(cl.user_id)
    my_username = str(getattr(cl, "username", "") or "vynox.lyrics")
    processed_comments = load_seen(PROCESSED_COMMENTS_FILE)
    following_set = get_account_following(cl, my_user_id)

    print("🔍 [Comment-to-DM] Scanning recent Reels for keyword comments...")

    clips = []
    try:
        raw_v1 = cl.user_clips_v1(my_user_id, amount=6)
        if isinstance(raw_v1, (list, tuple)) and raw_v1:
            clips = list(raw_v1)
    except Exception:
        clips = []
    if not clips:
        try:
            raw_v2 = cl.user_clips(my_user_id, amount=6)
            if isinstance(raw_v2, (list, tuple)):
                clips = list(raw_v2)
        except Exception as e:
            print(f"⚠️ Error fetching reels: {e}")

    actions = 0

    for clip in clips:
        media_id = str(clip.pk)
        try:
            comments = cl.media_comments(media_id)
        except Exception:
            continue

        for c in comments:
            c_id = str(getattr(c, "pk", ""))
            c_user = getattr(c, "user", None)
            c_user_pk = str(getattr(c_user, "pk", None) or getattr(c, "user_id", ""))
            c_author = str(getattr(c_user, "username", "") or "unknown")
            c_fullname = str(getattr(c_user, "full_name", "") or "")

            if not c_id or c_user_pk == my_user_id or c_id in processed_comments:
                continue

            if is_friend_or_family(c_author, c_user_pk, c_fullname, following_set=following_set):
                print(f"   🛡️ [Family/Friend-Shield] Skipped comment from @{c_author}.")
                continue

            if was_contacted_recently(c_user_pk):
                processed_comments.add(c_id)
                continue

            c_text = (getattr(c, "text", "") or "").strip()
            matched = match_intent(c_text, {
                "wallpaper": keywords.get("wallpaper", []),
                "lyrics": keywords.get("lyrics", []),
                "preset": keywords.get("preset", []),
                "song_inquiry": keywords.get("song_inquiry", []),
            })
            if not matched:
                continue

            tpl = random.choice(dm_templates.get(matched, ["Here is your link 🖤:\n{wallpaper_link}"]))
            dm_text = mutate_message_for_antispam(tpl, links)

            is_approved, audit_reason = sentinel_ai.pre_send_audit(
                sender_account=my_username,
                recipient_username=c_author,
                thread_id="",
                message_text=dm_text,
                item_type="text",
            )
            if not is_approved:
                print(f"   🚫 [Sentinel Blocked] Comment DM to @{c_author}: {audit_reason}")
                continue

            print(f"   🎯 Found [{matched.upper()}] request from fan @{c_author}: \"{c_text}\"")
            if dry_run:
                print(f"   [DRY-RUN] Would like, reply \"{comment_replies[0]}\", and DM @{c_author}")
                actions += 1
                if actions >= max_actions:
                    break
                continue

            time.sleep(random.uniform(8.0, 14.0))
            try:
                comment_target_pk = int(c_id) if str(c_id).isdigit() else c_id
                cl.comment_like(comment_target_pk)
            except Exception as e:
                if insta_local_post.is_restriction_error(e):
                    trip_ban_shield(str(e))
                    return actions

            time.sleep(random.uniform(6.0, 12.0))
            try:
                comment_reply_text = random.choice(comment_replies)
                reply_target_pk = int(c_id) if str(c_id).isdigit() else c_id
                cl.media_comment(media_id, comment_reply_text, replied_to_comment_id=reply_target_pk)
            except Exception as e:
                if insta_local_post.is_restriction_error(e):
                    trip_ban_shield(str(e))
                    return actions

            time.sleep(random.uniform(7.0, 15.0))
            try:
                target_uid = int(c_user_pk) if str(c_user_pk).isdigit() else c_user_pk
                cl.direct_send(dm_text, user_ids=[target_uid])
                record_contacted_user(c_user_pk)
                print(f"   📬 Delivered {matched} link to @{c_author} via DM!")
            except Exception as e:
                if insta_local_post.is_restriction_error(e):
                    trip_ban_shield(str(e))
                    return actions

            processed_comments.add(c_id)
            actions += 1
            if actions >= max_actions:
                break

        if actions >= max_actions:
            break

    if not dry_run:
        save_seen(PROCESSED_COMMENTS_FILE, processed_comments)
    print(f"✅ Comment-to-DM scan complete. Fulfilled {actions} funnel request(s).")
    return actions


def run(mode="all", dry_run=False, max_actions=3):
    print("=" * 65)
    print(f"🛡️ VYNOX ANTI-BAN HUMAN DM & COMMENT FUNNEL (Mode: {mode.upper()})")
    print(f"⏰ Local Time: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S IST')}")
    print(f"🌙 Sleep Window Active: {is_sleep_window()}")
    print(f"🧪 Dry Run: {dry_run} | Action Cap: {max_actions}")
    print("=" * 65)

    if is_sleep_window():
        print("🌙 Nighttime in India (01:30–07:00 IST). Sleeping to mimic real human patterns.")
        return 0

    if is_booster_paused():
        print("🛡️ Cooldown or Kill-Switch active. Halting safely.")
        return 0

    try:
        cl = insta_local_post.get_client()
    except Exception as e:
        print(f"💥 Failed to authenticate Instagram client: {e}")
        return 1

    if mode in ["inbox", "all"]:
        process_inbox(cl=cl, dry_run=dry_run, max_actions=max_actions)

    if mode in ["comments", "all"]:
        sweep_funnel_comments(cl=cl, dry_run=dry_run, max_actions=max_actions)

    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vynox Anti-Ban Human DM & Comment Funnel")
    parser.add_argument("--mode", choices=["inbox", "comments", "all"], default="all", help="Operation mode")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and simulate without live network mutation")
    parser.add_argument("--max-actions", type=int, default=3, help="Maximum safe actions per run (anti-ban capped)")
    args = parser.parse_args()

    sys.exit(run(mode=args.mode, dry_run=args.dry_run, max_actions=args.max_actions))
