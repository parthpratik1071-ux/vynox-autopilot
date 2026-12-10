#!/usr/bin/env python3
"""
Automated Daily Trending Song Discovery & Reel Producer (@vynox.lyrics)
Maintains a high-retention DHH + Indie catalog (15-22s loops) alternating
Early 2D Sunset Anime <-> Dual-Engine Dark 3D for the daily 20:30 IST drop.
"""

import os
import sys
import json
import time
import subprocess
import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SERIES_DIR = BASE_DIR / "projects" / "series-romantic-animations"
QUEUE_DIR = BASE_DIR / "projects" / "queue"
CATALOG_FILE = BASE_DIR / "projects" / "trending_audio_catalog.json"
LOG_FILE = BASE_DIR / "projects" / "trend_producer.log"

FFMPEG = "/home/pratik/.local/bin/ffmpeg"
FFPROBE = "/home/pratik/.local/bin/ffprobe"
YTDLP = "/home/pratik/.local/bin/yt-dlp"

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# Curated High-Viral Trending Seed Catalog (Refreshed continuously)
CURATED_TRENDING_CANDIDATES = [
    {
        "id": "alag_aasmaan",
        "title": "Alag Aasmaan",
        "artist": "Anuv Jain",
        "query": "Anuv Jain Alag Aasmaan official",
        "start_sec": 50.0,
        "duration": 24.0,
        "theme": "Long-distance romance across miles under the same glowing moonlit sky",
        "lines": [
            {"start": 0.5, "end": 5.5, "text": "{\\c&H003CE0FF&}Dil ko mere{\\c&H00FFFFFF&} yeh hai pata..."},
            {"start": 5.5, "end": 12.0, "text": "Ke milon ka yeh {\\c&H00FFB040&}faasla hai{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 18.0, "text": "{\\c&H003CE0FF&}Alag aasmaan bhi hai{\\c&H00FFFFFF&} toh kya?..."},
            {"start": 18.0, "end": 23.5, "text": "Yeh dil {\\c&H0055EEFF&}na maane{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Dil ko mere yeh hai pata, ke milon ka yeh faasla hai... Alag aasmaan bhi hai toh kya? 🌙✨\n\nNo matter how many miles lie between us, we are looking at the exact same moon. Tag your favourite long-distance person. 💫\n\nArt & Animation: @vynox_00000\nSong: Alag Aasmaan • Anuv Jain\n\n#anuvjain #alagaasmaan #longdistancerelationship #2danimation #lovesongs #aestheticreels #watercolorart #coupleanimation #reelsindia #trendingreels #explorepage"
    },
    {
        "id": "waqt_ki_baatein",
        "title": "Waqt Ki Baatein",
        "artist": "Dream Note",
        "query": "Dream Note Waqt Ki Baatein official audio",
        "start_sec": 54.0,
        "duration": 25.0,
        "theme": "Nostalgic train window sunset, autumn leaves, comforting warm scarf",
        "lines": [
            {"start": 0.5, "end": 7.5, "text": "Kabhi toh mil hi jaayega {\\c&H003CE0FF&}tujhko humsafar{\\c&H00FFFFFF&}..."},
            {"start": 7.5, "end": 15.5, "text": "Tujhme na kami koi hai, {\\c&H00FFB040&}bas tera ye din bura hai{\\c&H00FFFFFF&}..."},
            {"start": 15.5, "end": 20.5, "text": "Waqt ki ye {\\c&H003CE0FF&}baatein hain...{\\c&H00FFFFFF&}"},
            {"start": 20.5, "end": 24.5, "text": "{\\c&H0055EEFF&}Ise gujar jaane do...{\\c&H00FFFFFF&}"}
        ],
        "caption": "Tujhme na kami koi hai, bas tera ye din bura hai... Waqt ki ye baatein hain, ise gujar jaane do. 🍂🚂🌅\n\nA gentle reminder that bad days don't define your forever. Send this comfort to someone having a tough day. 🤍\n\nArt & Animation: @vynox_00000\nSong: Waqt Ki Baatein • Dream Note\n\n#dreamnote #waqtkibaatein #comfortsong #2danimation #aestheticreels #indiesongs #watercolorart #hearttouching #viralreels #reelsindia #explorepage"
    },
    {
        "id": "samjho_na",
        "title": "Samjho Na",
        "artist": "Aditya Rikhari",
        "query": "Aditya Rikhari Samjho Na official audio",
        "start_sec": 42.0,
        "duration": 22.0,
        "theme": "Cozy rooftop sunset, boy singing with acoustic guitar, girl listening softly",
        "lines": [
            {"start": 0.5, "end": 5.5, "text": "{\\c&H003CE0FF&}Samjho na kuchh toh{\\c&H00FFFFFF&} samjho na..."},
            {"start": 5.5, "end": 11.0, "text": "Kyun dil mera {\\c&H00FFB040&}tumse juda{\\c&H00FFFFFF&}..."},
            {"start": 11.0, "end": 16.5, "text": "{\\c&H003CE0FF&}Khwabon mein aake{\\c&H00FFFFFF&} rukte ho kyun?..."},
            {"start": 16.5, "end": 21.5, "text": "Bas itna hume {\\c&H0055EEFF&}samjha do na{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Samjho na kuchh toh samjho na... kyun dil mera tumse juda? 🎸🌅✨\n\nGolden rooftop sunset, gentle guitar chords, and words you were too shy to say out loud. Tag that one person who never needs an explanation. ❤️✨\n\nArt & Animation: @vynox_00000\nSong: Samjho Na • Aditya Rikhari\n\n#adityarikhari #samjhona #indieacoustic #coupleromance #2danimation #indieindia #watercolorart #aestheticreels #reelsindia #viralreels #explorepage"
    },
    {
        "id": "ishq_faheem",
        "title": "Ishq",
        "artist": "Faheem Abdullah & Rauhan Malik",
        "query": "Faheem Abdullah Ishq official audio",
        "start_sec": 38.0,
        "duration": 24.0,
        "theme": "Misty valley pine trees, snow falling gently, warm Kashmiri tea shared between lovers",
        "lines": [
            {"start": 0.5, "end": 6.0, "text": "{\\c&H003CE0FF&}Ye ishq nahi aasan{\\c&H00FFFFFF&}..."},
            {"start": 6.0, "end": 12.0, "text": "Bas itna samajh {\\c&H00FFB040&}lijiye{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 18.0, "text": "Ek aag ka {\\c&H003CE0FF&}dariya hai{\\c&H00FFFFFF&}..."},
            {"start": 18.0, "end": 23.5, "text": "Aur {\\c&H0055EEFF&}doob ke jaana hai{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Ye ishq nahi aasan... ek aag ka dariya hai aur doob ke jaana hai. 🏔️❄️☕\n\nMisty pine valleys, quiet winter snowfall, and a love that weathers every cold storm. Send this to the one who makes your world warm. 🤍✨\n\nArt & Animation: @vynox_00000\nSong: Ishq • Faheem Abdullah & Rauhan Malik\n\n#faheemabdullah #ishq #kashmir #winterromance #2danimation #indieindia #lofiindia #watercolorart #hearttouching #viralreels #reelsindia #explorepage"
    },
    {
        "id": "kasoor",
        "title": "Kasoor",
        "artist": "Prateek Kuhad",
        "query": "Prateek Kuhad Kasoor official audio",
        "start_sec": 28.0,
        "duration": 22.0,
        "theme": "Fairy lights in bedroom, Polaroid photos on fairy string, gentle laughing smile",
        "lines": [
            {"start": 0.5, "end": 5.5, "text": "{\\c&H003CE0FF&}Kya karein hum kasoor{\\c&H00FFFFFF&} jo hua..."},
            {"start": 5.5, "end": 11.0, "text": "Kyun lage ke {\\c&H00FFB040&}tu hai yahan{\\c&H00FFFFFF&}..."},
            {"start": 11.0, "end": 16.5, "text": "{\\c&H003CE0FF&}Kyun teri yaadein{\\c&H00FFFFFF&} aati hain?..."},
            {"start": 16.5, "end": 21.5, "text": "Aur {\\c&H0055EEFF&}muskura jaati hain{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Kyun teri yaadein aati hain, aur muskura jaati hain... 📸✨💛\n\nWarm bedroom fairy lights, Polaroid smiles, and moments that stay preserved forever in time. Tag your favorite memory. 🌻🤍\n\nArt & Animation: @vynox_00000\nSong: Kasoor • Prateek Kuhad\n\n#prateekkuhad #kasoor #acousticromance #2danimation #indieindia #aestheticlyrics #watercolorart #comfortreel #reelsindia #viralreels #explorepage"
    },
    {
        "id": "sajde_faheem",
        "title": "Sajde",
        "artist": "Faheem Abdullah & Huzaif Nazar",
        "query": "Faheem Abdullah Sajde official audio",
        "start_sec": 35.0,
        "duration": 22.0,
        "theme": "Photorealistic 3D winter dusk courtyard lanterns & quiet heartfelt prayers",
        "lines": [
            {"start": 0.5, "end": 6.0, "text": "{\\c&H003CE0FF&}Sajde kiye hain laakhon{\\c&H00FFFFFF&}..."},
            {"start": 6.0, "end": 12.0, "text": "Laakhon duayein {\\c&H00FFB040&}maangi{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 17.5, "text": "Paya hai maine phir {\\c&H003CE0FF&}tujhe{\\c&H00FFFFFF&}..."},
            {"start": 17.5, "end": 21.5, "text": "{\\c&H0055EEFF&}Chaahat ki har hadh se aage{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Sajde kiye hain laakhon... laakhon duayein maangi. 🕯️🌙✨\n\nPhotorealistic 3D winter evening cinema. Tag someone worth every prayer. 🤍\n\nVisuals & 3D Direction: @vynox_00000\nSong: Sajde • Faheem Abdullah & Huzaif Nazar\n\n#sajde #faheemabdullah #3dcinema #aifilmmaking #indieindia #reelsindia #trendingreels #explorepage"
    },
    {
        "id": "co2_prateek",
        "title": "Co2",
        "artist": "Prateek Kuhad",
        "query": "Prateek Kuhad Co2 official audio",
        "start_sec": 42.0,
        "duration": 22.0,
        "theme": "Photorealistic 3D late-night balcony lights & soft golden nostalgia",
        "lines": [
            {"start": 0.5, "end": 6.0, "text": "Maybe I was {\\c&H003CE0FF&}born to hold you{\\c&H00FFFFFF&}..."},
            {"start": 6.0, "end": 12.0, "text": "In the quiet glow of {\\c&H00FFB040&}midnight rain{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 17.5, "text": "Nothing else {\\c&H003CE0FF&}comes close to you{\\c&H00FFFFFF&}..."},
            {"start": 17.5, "end": 21.5, "text": "{\\c&H0055EEFF&}You are all I breathe...{\\c&H00FFFFFF&}"}
        ],
        "caption": "Nothing else comes close to you... ✨🌧️💛\n\nPhotorealistic 3D acoustic cinema. Send this to your favorite person tonight. 🤍\n\nVisuals & 3D Direction: @vynox_00000\nSong: Co2 • Prateek Kuhad\n\n#prateekkuhad #co2 #3dcinema #indieacoustic #aifilmmaking #reelsindia #trendingreels #explorepage"
    },
    {
        "id": "cold_mess_prateek",
        "title": "cold/mess",
        "artist": "Prateek Kuhad",
        "query": "Prateek Kuhad cold mess official audio",
        "start_sec": 48.0,
        "duration": 22.0,
        "theme": "Photorealistic 3D rainy window reflections & bittersweet warmth",
        "lines": [
            {"start": 0.5, "end": 6.0, "text": "When I feel {\\c&H003CE0FF&}cold{\\c&H00FFFFFF&}, I'll keep you close..."},
            {"start": 6.0, "end": 12.0, "text": "Even through the {\\c&H00FFB040&}mess we made{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 17.5, "text": "I wish I could {\\c&H003CE0FF&}leave you{\\c&H00FFFFFF&}..."},
            {"start": 17.5, "end": 21.5, "text": "My love, {\\c&H0055EEFF&}when I feel cold...{\\c&H00FFFFFF&}"}
        ],
        "caption": "I wish I could leave you... my love, when I feel cold. 🌧️💔✨\n\nPhotorealistic 3D cinema edit. Tag someone who gets this song. 🤍\n\nVisuals & 3D Direction: @vynox_00000\nSong: cold/mess • Prateek Kuhad\n\n#coldmess #prateekkuhad #3dcinema #indieindia #reelsindia #trendingreels #explorepage"
    },
    {
        "id": "afsanay_ys",
        "title": "Afsanay",
        "artist": "Young Stunners",
        "style": "3d_dual",
        "youtube_id": "2WQI83Gbeag",
        "start_sec": 19.8,
        "duration": 19.8,
        "theme": "Spider-Man rain neon rooftop bokeh, dark obsidian storm shadows, crimson mirror verse",
        "caption": "Main duniya ko dikhta nahi hoon... Comment WALLPAPER for 9:16 frames 📲\n\nVisuals: @vynox.lyrics • Afsanay — Young Stunners\n#afsanay #youngstunners #talhaanjum #dhh #lyricreels"
    },
    {
        "id": "jo_tum_mere_ho",
        "title": "Jo Tum Mere Ho",
        "artist": "Anuv Jain",
        "style": "2d_aep",
        "youtube_id": "1LCbt3CcaH8",
        "start_sec": 39.1,
        "duration": 20.6,
        "theme": "2D anime golden sunset train station, sunlit acoustic room, twilight balcony",
        "caption": "Jo tum mere ho... Comment WALLPAPER for 2D Sunset lockscreens 🌅📲\n\nVisuals: @vynox.lyrics • Jo Tum Mere Ho — Anuv Jain\n#jotummereho #anuvjain #2danime #indieindia #lyricreels"
    },
    {
        "id": "haseen_talwiinder",
        "title": "Haseen",
        "artist": "Talwiinder",
        "style": "3d_dual",
        "youtube_id": "IltsOcCj1Ak",
        "start_sec": 65.2,
        "duration": 20.2,
        "theme": "Dark 3D crimson neon rain alley, rainy car windshield, glowing ember night",
        "caption": "Tere ishq da jaam haseen ae... Comment WALLPAPER for 3D dark frames 🕯️📲\n\nVisuals: @vynox.lyrics • Haseen — Talwiinder\n#haseen #talwiinder #dhh #indieindia #lyricreels"
    },
    {
        "id": "finding_her_kushagra",
        "title": "Finding Her",
        "artist": "Kushagra",
        "style": "2d_aep",
        "youtube_id": "dHDkRGoMv5U",
        "start_sec": 33.5,
        "duration": 18.0,
        "theme": "2D sunset cafe terrace fairy lights, evening petals, starry highway overpass",
        "caption": "Jaana, mere sawaalon ka manzar tu... Comment WALLPAPER for 2D Sunset frames 🌅📲\n\nVisuals: @vynox.lyrics • Finding Her — Kushagra\n#findingher #kushagra #2danime #sunsetlyrics #lyricreels"
    },
    {
        "id": "4am_in_karachi",
        "title": "4AM in Karachi",
        "artist": "Talha Anjum",
        "style": "3d_dual",
        "youtube_id": "yHpIMxjcYIU",
        "start_sec": 42.0,
        "duration": 18.0,
        "theme": "Late-night 3D rain highway, lone glowing cigarette ember, noir skyline",
        "caption": "4AM in Karachi... late night thoughts hitting harder. 🥀🕯️\n\nVisuals: @vynox.lyrics • 4AM in Karachi — Talha Anjum\n#4aminkarachi #talhaanjum #dhh #desihiphop #lyricreels"
    },
    {
        "id": "wishes_hasan_raheem",
        "title": "Wishes",
        "artist": "Hasan Raheem",
        "style": "2d_aep",
        "youtube_id": "oE7lU2qj4rY",
        "start_sec": 45.0,
        "duration": 18.5,
        "theme": "2D anime twilight rooftop breeze, glowing amber horizon & warm headphones",
        "caption": "Teri yaadein aur yeh shaam... 🌅🎧\n\nVisuals: @vynox.lyrics • Wishes — Hasan Raheem\n#wishes #hasanraheem #talwiinder #2danime #dhh #lyricreels"
    },
    {
        "id": "jaan_e_jaan_aditya",
        "title": "Jaan-E-Jaan",
        "artist": "Aditya Rikhari & Farhan Khan",
        "query": "Aditya Rikhari Jaan E Jaan official audio",
        "start_sec": 30.0,
        "duration": 22.0,
        "theme": "Photorealistic 3D dusk terrace fairy lights & tender gaze",
        "lines": [
            {"start": 0.5, "end": 6.0, "text": "{\\c&H003CE0FF&}Jaan-e-jaan{\\c&H00FFFFFF&}, sun zara..."},
            {"start": 6.0, "end": 12.0, "text": "Dil ki har {\\c&H00FFB040&}dastaan{\\c&H00FFFFFF&}..."},
            {"start": 12.0, "end": 17.5, "text": "Tere hi {\\c&H003CE0FF&}naam likhi hai{\\c&H00FFFFFF&}..."},
            {"start": 17.5, "end": 21.5, "text": "{\\c&H0055EEFF&}Meri har subah aur shaam{\\c&H00FFFFFF&}..."}
        ],
        "caption": "Jaan-e-jaan, sun zara... meri har subah aur shaam tere naam. 🌅💫✨\n\nPhotorealistic 3D cinema edit. Tag your forever person. 💛\n\nVisuals & 3D Direction: @vynox_00000\nSong: Jaan-E-Jaan • Aditya Rikhari & Farhan Khan\n\n#jaanejaan #adityarikhari #3dcinema #aifilmmaking #reelsindia #trendingreels #explorepage"
    }
]

def log(msg):
    ts = datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    f_msg = f"[{ts}] {msg}"
    print(f_msg)
    with open(LOG_FILE, "a") as f:
        f.write(f_msg + "\n")

sys.path.insert(0, str(BASE_DIR / "scripts"))
import duplicate_guard

def discover_next_trending():
    log("🔍 Scanning candidate catalog through Zero-Repeat Duplicate Guard...")
    for candidate in CURATED_TRENDING_CANDIDATES:
        is_dup, reason = duplicate_guard.is_duplicate_song(candidate["title"], candidate["artist"])
        if is_dup:
            log(f"⏭️ Skipping duplicate: {candidate['title']} ({reason})")
            continue
        log(f"🎯 Selected next unique trending track: {candidate['title']} by {candidate['artist']}")
        return candidate
    log("ℹ️ All curated songs have already been produced or queued!")
    return None

def main():
    log("=======================================================")
    log("🚀 Daily Trending Reel Discovery & Production Check")
    log("=======================================================")
    
    candidate = discover_next_trending()
    if not candidate:
        log("✅ Catalog fully up to date. Queue is well-supplied!")
        return 0
    
    log(f"🎵 Candidate: {candidate['title']} • {candidate['artist']}")
    log(f"🎨 Theme: {candidate['theme']}")
    log(f"⏱️ Duration: {candidate['duration']}s")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
