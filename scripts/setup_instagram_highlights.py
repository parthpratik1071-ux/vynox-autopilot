#!/usr/bin/env python3
"""
Automated Instagram Highlights & Studio Avatar Setup for @vynox.lyrics
Creates 4 aesthetic Musical Story Highlights with custom gold-on-obsidian covers:
1. 2D SUNSET -> projects/brand_identity/highlight_2d_sunset.jpg
2. DARK 3D   -> projects/brand_identity/highlight_dark_3d.jpg
3. DHH HITS  -> projects/brand_identity/highlight_dhh_hits.jpg
4. INDIE 2AM -> projects/brand_identity/highlight_indie_2am.jpg
And updates profile avatar to studio_avatar_lyrics.jpg.
"""

import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import insta_local_post

BRAND_DIR = BASE_DIR / "projects" / "brand_identity"
STORIES_DIR = BRAND_DIR / "music_stories"
LEGACY_TITLES = {"ANIME", "LORE", "MANGA", "PLAYLIST"}

CATEGORIES = [
    {
        "title": "2D SUNSET",
        "story_video": STORIES_DIR / "music_story_2d_sunset.mp4",
        "story_card": BASE_DIR / "projects/series-dhh-lyric-videos/jhol-maanu-annural-khalid/output/cover.jpg",
        "cover_icon": BRAND_DIR / "highlight_2d_sunset.jpg",
        "caption": "✦ Jhol • Maanu & Annural Khalid (2D Sunset Anime) 🌅🎧",
    },
    {
        "title": "DARK 3D",
        "story_video": STORIES_DIR / "music_story_dark_3d.mp4",
        "story_card": BASE_DIR / "projects/series-dhh-lyric-videos/cold-hours-aleemrk/output/cover.jpg",
        "cover_icon": BRAND_DIR / "highlight_dark_3d.jpg",
        "caption": "✦ Cold Hours • Aleemrk (Dark 3D Dual-Engine) 🕯️🎬",
    },
    {
        "title": "DHH HITS",
        "story_video": STORIES_DIR / "music_story_dhh_hits.mp4",
        "story_card": BASE_DIR / "projects/series-dhh-lyric-videos/01-downers-at-dusk/output/cover.jpg",
        "cover_icon": BRAND_DIR / "highlight_dhh_hits.jpg",
        "caption": "✦ Downers At Dusk • Talha Anjum & Umair 🥀🎧",
    },
    {
        "title": "INDIE 2AM",
        "story_video": STORIES_DIR / "music_story_indie_2am.mp4",
        "story_card": BASE_DIR / "projects/series-dhh-lyric-videos/co2-prateek-kuhad/output/cover.jpg",
        "cover_icon": BRAND_DIR / "highlight_indie_2am.jpg",
        "caption": "✦ Co2 • Prateek Kuhad (Late Night Indie) 🌙✨",
    },
]


def setup_highlights(dry_run: bool = False):
    print("🚀 Initializing Instagram Highlights & Brand Setup for @vynox.lyrics...")
    cl = insta_local_post.get_client(interactive=False)

    # 1. Update Profile Picture Avatar
    avatar_path = BRAND_DIR / "studio_avatar_lyrics.jpg"
    if not avatar_path.exists():
        avatar_path = BRAND_DIR / "studio_avatar.jpg"
    if avatar_path.exists():
        print(f"\n👤 Profile Picture target: {avatar_path.name}")
        if not dry_run:
            try:
                cl.account_change_picture(avatar_path)
                print("✅ Profile avatar updated successfully!")
            except Exception as e:
                print(f"⚠️ Profile avatar update notice: {e}")

    # 2. Check & clear legacy @vynox_00000 highlights if present
    print("\n🔍 Checking existing highlights on @vynox.lyrics...")
    existing = {}
    try:
        for h in cl.user_highlights(cl.user_id):
            upper_t = h.title.upper()
            print(f"   Found highlight: '{h.title}' (ID: {h.pk})")
            if upper_t in LEGACY_TITLES:
                if dry_run:
                    print(f"   [DRY-RUN] Would remove legacy highlight '{h.title}'")
                else:
                    print(f"   🗑️ Removing legacy highlight '{h.title}' (ID: {h.pk})...")
                    cl.highlight_delete(h.pk)
                    time.sleep(2)
            else:
                existing[upper_t] = h
    except Exception as e:
        print(f"   Notice: {e}")

    # 3. Create or update each musical lyric highlight category
    for cat in CATEGORIES:
        title = cat["title"]
        cover_icon = cat["cover_icon"]
        story_video = cat["story_video"]
        story_card = cat["story_card"]
        caption = cat["caption"]

        print(f"\n==================================================")
        print(f"🌟 Setting up Highlight: [{title}]")

        if title in existing:
            hl = existing[title]
            print(f"ℹ️ Highlight '{title}' already exists (ID: {hl.pk}). Updating cover...")
            if not dry_run and cover_icon.exists():
                try:
                    cl.highlight_change_cover(hl.pk, cover_icon)
                    print(f"✅ Cover updated for '{title}'!")
                except Exception as e:
                    print(f"⚠️ Cover update notice: {e}")
            continue

        if dry_run:
            src_name = story_video.name if story_video.exists() else story_card.name
            print(f"   [DRY-RUN] Would upload story ({src_name}) + create '{title}' with cover {cover_icon.name}")
            continue

        story_pk = None
        if story_video.exists():
            print(f"🎶 Uploading musical Story clip: {story_video.name}...")
            try:
                thumb_path = Path(f"{story_video}.thumb.jpg")
                if not thumb_path.exists():
                    subprocess.run([
                        "ffmpeg", "-y", "-ss", "1.0", "-i", str(story_video),
                        "-frames:v", "1", "-q:v", "2", str(thumb_path)
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                story = cl.video_upload_to_story(path=story_video, thumbnail=thumb_path, caption=caption)
                story_pk = str(getattr(story, "pk", ""))
                print(f"✅ Musical Story published! (PK: {story_pk})")
                time.sleep(3)
            except Exception as e:
                print(f"⚠️ Musical story upload error: {e}")
        elif story_card.exists():
            print(f"📸 Uploading story cover card: {story_card.name}...")
            try:
                story = cl.photo_upload_to_story(path=story_card, caption=caption)
                story_pk = str(getattr(story, "pk", ""))
                print(f"✅ Story published! (PK: {story_pk})")
                time.sleep(3)
            except Exception as e:
                print(f"⚠️ Story upload error: {e}")

        if not story_pk:
            print(f"❌ Cannot create highlight '{title}': no story uploaded.")
            continue

        print(f"✨ Creating Highlight '{title}' on Instagram profile...")
        try:
            new_hl = cl.highlight_create(title=title, story_ids=[story_pk])
            print(f"🎉 Highlight '{title}' created successfully! (ID: {new_hl.pk})")
            time.sleep(2)

            if cover_icon.exists():
                print(f"🎨 Setting custom cover icon: {cover_icon.name}...")
                cl.highlight_change_cover(new_hl.pk, cover_icon)
                print(f"✅ Custom cover applied to '{title}'!")
        except Exception as e:
            print(f"⚠️ Error creating highlight '{title}': {e}")

        time.sleep(4)

    # 4. Verify Final State
    print("\n" + "=" * 50)
    print("📊 Verifying live highlights on @vynox.lyrics:")
    try:
        final_hls = cl.user_highlights(cl.user_id)
        for h in final_hls:
            print(f"   ✨ Highlight: {h.title} | ID: {h.pk} | Items: {h.media_count}")
        print(f"Total live highlights: {len(final_hls)}")
    except Exception as e:
        print(f"Verification notice: {e}")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    setup_highlights(dry_run=("--dry-run" in sys.argv))
