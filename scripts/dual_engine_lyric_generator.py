#!/usr/bin/env python3
"""
Vynox Dual-Engine + Dopamine Addiction Loop Lyric Reel Generator (LYRIC VIDEOS ONLY)

Combines all three reference systems:
1. Engine A (`engine3d/vfx_mesh`): Three.js WebGL 3D camera, volumetric spotlight,
   3D floor grid, rotating 3D wireframe polyhedron + orbital ring, and 3D dust motes.
2. Engine B (`engine3d/spatial_parallax`): Depth Anything V2 Small ONNX Z-depth extraction
   + disocclusion-inpainted multi-layer 3D spatial parallax.
3. Dopamine Addiction Loop (`Dgh0T2_KxNa`) + Illusion of Life (`DghnZougsU3`) + Crimson
   Editorial Typography (`Dgfa1KsuqU3`):
   - 4-Step Narrative Loop: STAKES -> BIG QUESTION -> HEAD FAKE -> RE-HOOK
   - Cubic-bezier easing, anticipation pullback, follow-through lag, specular bloom & QA gates.
"""
import argparse
import datetime
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1920
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

sys.path.insert(0, str(REPO_ROOT / "engine3d"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import os
import studio  # noqa: E402
import duplicate_guard  # noqa: E402
import aep_cinema_engine  # noqa: E402


# ---------- Built-in Viral Lyric Catalog (DHH & Indie Only) ----------
LYRIC_CATALOG = {
    "cold_hours": {
        "slug": "cold-hours-aleemrk",
        "title": "Cold Hours — Aleemrk | Dual-3D Lyric Reel",
        "song_title": "Cold Hours",
        "artist": "Aleemrk • Prod. Umair",
        "youtube_id": "f-x83gtvqgA",
        "start_sec": 39.5,
        "duration": 29.5,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["sleepless_chair", "cracked_clock", "diverging_roads"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 2.9, "flag": "2"},
            {"t": 5.6, "flag": "3"},
            {"t": 14.6, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 4.80, "type": "sub_swell", "dur": 0.8, "gain_db": -15},
            {"t": 5.60, "type": "kick_impact", "gain_db": -14},
            {"t": 14.60, "type": "tick_snap", "gain_db": -16},
            {"t": 22.80, "type": "kick_impact", "gain_db": -15},
        ],
        "beats": [
            {"id": "c1", "start": 0.1, "end": 2.9, "mode": "capsule", "setup": "Jaana teri yaadein", "words": ["mujhe", "sone", "nahi", "deti"], "impact_t": 1.1},
            {"id": "c2", "start": 2.9, "end": 5.6, "mode": "capsule", "setup": "Lete-lete is bistar pe", "words": ["kab", "ho", "jaata", "savera"], "impact_t": 4.0},
            {"id": "c3", "start": 5.6, "end": 8.6, "mode": "mirror", "setup": "Mujhe nahi pata hai", "impact": "MAT POOCHO NA", "impact_t": 6.8, "style": "crimson_mirror"},
            {"id": "c4", "start": 8.6, "end": 11.6, "mode": "capsule", "setup": "Apne khwaab poore karne", "words": ["sab", "kho", "dunga"], "impact_t": 10.1},
            {"id": "c5", "start": 11.6, "end": 14.6, "mode": "mirror", "setup": "Pehle hi sab kho chuka", "impact": "KYA KHAAK KHO DUNGA", "impact_t": 13.0, "style": "crimson_mirror"},
            {"id": "c6", "start": 14.6, "end": 18.8, "mode": "echo", "setup": "Akelepan mein lagta hai", "impact": "POORI RAAT RO DUNGA", "impact_t": 15.8, "style": "ivory_echo"},
            {"id": "c7", "start": 18.8, "end": 22.8, "mode": "capsule", "setup": "Asliyat se bhaag ke", "words": ["jaaunga", "kahan", "main", "bata", "de"], "impact_t": 20.1},
            {"id": "c8", "start": 22.8, "end": 25.0, "mode": "capsule", "setup": "Zindagi tamasha jo kamata", "words": ["woh", "udata", "chand", "bachata"], "impact_t": 23.6},
            {"id": "c9", "start": 25.0, "end": 27.6, "mode": "mirror", "setup": "Kyunki idhar kaafi pesh hote", "impact": "HAADSE", "impact_t": 26.4, "style": "crimson_mirror"},
            {"id": "c10", "start": 27.6, "end": 29.5, "mode": "echo", "setup": "Aleem...", "impact": "ALEEM...", "impact_t": 27.9, "style": "crimson_echo"},
        ],
        "caption": "Pehle hi sab kho chuka hoon... ab kya khaak kho dunga. 🥀🕯️\n\nAleemrk — Cold Hours (Prod. Umair).\nDual-3D WebGL + Depth Parallax lyric reel.\n\nComment the next DHH song you want visualised 👇🔥\n\n#coldhours #aleemrk #desihiphop #dhh #lyricvideo #kinetictypography #reelsindia #trendingreels",
    },
    "sajde": {
        "slug": "sajde-faheem-abdullah",
        "title": "Sajde — Faheem Abdullah | Dual-3D Lyric Reel",
        "song_title": "Sajde",
        "artist": "Faheem Abdullah & Huzaif Nazar",
        "youtube_id": "t9dUiCYJpiw",
        "start_sec": 51.8,
        "duration": 30.0,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["courtyard_lantern", "prayer_kneel", "burning_palm"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 3.5, "flag": "2"},
            {"t": 7.5, "flag": "3"},
            {"t": 19.6, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 6.60, "type": "sub_swell", "dur": 0.9, "gain_db": -15},
            {"t": 7.50, "type": "kick_impact", "gain_db": -14},
            {"t": 19.60, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "s1", "start": 1.4, "end": 3.5, "mode": "capsule", "setup": "", "words": ["Isliye..."], "impact_t": 1.6},
            {"id": "s2", "start": 3.5, "end": 7.5, "mode": "capsule", "setup": "Gaya mujhe", "words": ["chhod", "kar..."], "impact_t": 4.4},
            {"id": "s3", "start": 7.5, "end": 10.2, "mode": "capsule", "setup": "Zaaya sapne,", "words": ["zaaya", "apne..."], "impact_t": 8.4},
            {"id": "s4", "start": 10.2, "end": 13.5, "mode": "mirror", "setup": "Zaaya meri", "impact": "ZINDAGI HAI", "impact_t": 10.8, "style": "crimson_mirror"},
            {"id": "s5", "start": 13.5, "end": 16.4, "mode": "capsule", "setup": "Zaaya sapne,", "words": ["zaaya", "apne..."], "impact_t": 14.3},
            {"id": "s6", "start": 16.4, "end": 19.6, "mode": "echo", "setup": "Zaaya meri", "impact": "HAR KHUSHI HAI", "impact_t": 17.0, "style": "ivory_echo"},
            {"id": "s7", "start": 19.6, "end": 22.4, "mode": "capsule", "setup": "Zaaya sapne,", "words": ["zaaya", "apne..."], "impact_t": 20.4},
            {"id": "s8", "start": 22.4, "end": 25.6, "mode": "mirror", "setup": "Zaaya meri", "impact": "CHAAHATEIN HAIN", "impact_t": 23.0, "style": "crimson_mirror"},
            {"id": "s9", "start": 25.6, "end": 30.0, "mode": "echo", "setup": "Zaaya sapne, zaaya apne", "impact": "MERI HAR KHUSHI", "impact_t": 27.2, "style": "crimson_echo"},
        ],
        "caption": "Zaaya sapne, zaaya apne... zaaya meri zindagi hai. 🕯️🥀✨\n\nFaheem Abdullah & Huzaif Nazar — Sajde.\nDual-3D WebGL + Depth Parallax lyric experience.\n\nWhich song next? Drop it below 👇\n\n#sajde #faheemabdullah #3dlyricvideo #hindisongs #aestheticreels #reelsindia #trendingreels",
    },
    "co2": {
        "slug": "co2-prateek-kuhad",
        "title": "Co2 — Prateek Kuhad | Dual-3D Lyric Reel",
        "song_title": "Co2",
        "artist": "Prateek Kuhad",
        "youtube_id": "U2SVCCENLjE",
        "start_sec": 27.0,
        "duration": 29.0,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["moonlit_arch", "horizon_bridge", "skyline_starlight"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 5.9, "flag": "2"},
            {"t": 11.8, "flag": "3"},
            {"t": 20.8, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 11.00, "type": "sub_swell", "dur": 0.8, "gain_db": -16},
            {"t": 11.80, "type": "kick_impact", "gain_db": -15},
        ],
        "beats": [
            {"id": "p1", "start": 0.0, "end": 3.2, "mode": "capsule", "setup": "Nothing says I love you", "words": ["like", "your", "eyes"], "impact_t": 1.6},
            {"id": "p2", "start": 3.2, "end": 5.9, "mode": "mirror", "setup": "Fill my lips with", "impact": "CARBON DIOXIDE", "impact_t": 4.2, "style": "crimson_mirror"},
            {"id": "p3", "start": 5.9, "end": 9.2, "mode": "capsule", "setup": "I just wanna feel like", "words": ["I", "deserve", "you"], "impact_t": 7.2},
            {"id": "p4", "start": 9.2, "end": 11.8, "mode": "echo", "setup": "'Cuz you", "impact": "DESERVE ME", "impact_t": 9.9, "style": "ivory_echo"},
            {"id": "p5", "start": 11.8, "end": 14.8, "mode": "capsule", "setup": "Baby it's the way", "words": ["that", "you", "can", "see"], "impact_t": 12.6},
            {"id": "p6", "start": 14.8, "end": 17.8, "mode": "capsule", "setup": "What I'm missing, what", "words": ["I", "can", "never", "be"], "impact_t": 15.8},
            {"id": "p7", "start": 17.8, "end": 20.8, "mode": "capsule", "setup": "I just wanna feel like", "words": ["I", "deserve", "you"], "impact_t": 19.0},
            {"id": "p8", "start": 20.8, "end": 23.6, "mode": "mirror", "setup": "'Cuz you", "impact": "DESERVE ME", "impact_t": 21.6, "style": "crimson_mirror"},
            {"id": "p9", "start": 23.6, "end": 26.8, "mode": "capsule", "setup": "Maybe you were wrong", "words": ["and", "I", "was", "right"], "impact_t": 24.8},
            {"id": "p10", "start": 26.8, "end": 29.0, "mode": "echo", "setup": "Won't you stay", "impact": "ANOTHER NIGHT", "impact_t": 27.6, "style": "ivory_echo"},
        ],
        "caption": "Nothing says I love you like your eyes... 🌙🕯️\n\nPrateek Kuhad — Co2.\nDual-3D Depth Parallax + lyric visual.\n\n#co2 #prateekkuhad #indieindia #lyricvideo #3dcinema #reelsindia #aestheticreels",
    },
    "jhol": {
        "slug": "jhol-maanu-annural-khalid",
        "title": "Jhol — Maanu & Annural Khalid | 2D AEP Lyric Reel",
        "song_title": "Jhol",
        "artist": "Maanu & Annural Khalid",
        "render_mode": "2d_aep",
        "youtube_id": "-2RAq5o5pwc",
        "start_sec": 158.8,
        "duration": 29.5,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["rooftop_golden_hour", "lakeside_twilight_boat", "fairylight_balcony"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 5.1, "flag": "2"},
            {"t": 11.4, "flag": "3"},
            {"t": 22.8, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 10.60, "type": "sub_swell", "dur": 0.8, "gain_db": -15},
            {"t": 11.40, "type": "kick_impact", "gain_db": -14},
            {"t": 22.80, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "j1", "start": 0.0, "end": 5.1, "mode": "mirror", "setup": "Meri khwaahish", "impact": "TU...", "impact_t": 1.3, "style": "crimson_mirror"},
            {"id": "j2", "start": 5.1, "end": 7.6, "mode": "capsule", "setup": "Meri", "words": ["hasrat", "tu..."], "impact_t": 5.5},
            {"id": "j3", "start": 7.6, "end": 11.4, "mode": "capsule", "setup": "Assi tere utte marde ne", "words": ["mannde", "nai", "kyun?"], "impact_t": 9.3},
            {"id": "j4", "start": 11.4, "end": 14.5, "mode": "echo", "setup": "Hun te roz tennu", "impact": "CHAANDE JAANDE", "impact_t": 12.1, "style": "ivory_echo"},
            {"id": "j5", "start": 14.5, "end": 17.7, "mode": "mirror", "setup": "Tere husn te", "impact": "MARDE ASSI ROZ", "impact_t": 15.2, "style": "crimson_mirror"},
            {"id": "j6", "start": 17.7, "end": 22.8, "mode": "capsule", "setup": "Ki kariye", "words": ["sajna", "bol..."], "impact_t": 18.6},
            {"id": "j7", "start": 22.8, "end": 26.8, "mode": "mirror", "setup": "Haan, tere hi jhol te", "impact": "NACHDE SAARE", "impact_t": 24.1, "style": "crimson_mirror"},
            {"id": "j8", "start": 26.8, "end": 29.5, "mode": "capsule", "setup": "Tere pyaar ch", "words": ["kariye", "ki..."], "impact_t": 27.6},
        ],
        "caption": "Meri khwaahish tu... assi tere utte marde ne, mannde nai kyun? 🌅🕯️✨\n\nMaanu & Annural Khalid — Jhol.\n2D Sunset Anime • AEP Cinema lyric reel.\n\n#jhol #maanu #annuralkhalid #cokestudio #lyricvideo #reelsindia #aestheticreels",
    },
    "gumaan": {
        "slug": "gumaan-young-stunners",
        "title": "Gumaan — Young Stunners | Dual-3D Lyric Reel",
        "song_title": "Gumaan",
        "artist": "Talha Anjum • Talhah Yunus • Jokhay",
        "youtube_id": "jIQ0Dx-4peE",
        "start_sec": 22.2,
        "duration": 27.5,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["broken_mirror_room", "sleepless_chair", "skyline_starlight"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 3.0, "flag": "2"},
            {"t": 11.2, "flag": "3"},
            {"t": 22.6, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 10.40, "type": "sub_swell", "dur": 0.8, "gain_db": -15},
            {"t": 11.20, "type": "kick_impact", "gain_db": -14},
            {"t": 22.60, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "g1", "start": 0.0, "end": 3.0, "mode": "capsule", "setup": "Maafi talafi ki kaafi", "words": ["par", "aayi", "kaam", "nahi"], "impact_t": 1.2},
            {"id": "g2", "start": 3.0, "end": 5.8, "mode": "mirror", "setup": "Ji aap woh leti", "impact": "MERA NAAM NAHI", "impact_t": 4.2, "style": "crimson_mirror"},
            {"id": "g3", "start": 5.8, "end": 11.2, "mode": "capsule", "setup": "Just talking does not", "words": ["make", "the", "pain", "go"], "impact_t": 8.4},
            {"id": "g4", "start": 11.2, "end": 14.6, "mode": "capsule", "setup": "Tu hi aag, tu hi", "words": ["uspe", "padti", "baarish"], "impact_t": 12.6},
            {"id": "g5", "start": 14.6, "end": 18.6, "mode": "mirror", "setup": "Main woh khaali haveli", "impact": "TU AKELI WAARIS", "impact_t": 16.0, "style": "crimson_mirror"},
            {"id": "g6", "start": 18.6, "end": 22.6, "mode": "capsule", "setup": "Tu hi chhaaon, tu hi dhoop", "words": ["rangon", "ke", "saath", "roop"], "impact_t": 19.8},
            {"id": "g7", "start": 22.6, "end": 27.5, "mode": "echo", "setup": "Tu jitni khoobsurat,", "impact": "ZYADA DOOR", "impact_t": 24.4, "style": "ivory_echo"},
        ],
        "caption": "Tu hi aag, tu hi uspe padti baarish... 🥀🕯️\n\nYoung Stunners — Gumaan (Prod. Jokhay).\nDual-3D WebGL + Depth Parallax lyric reel.\n\n#gumaan #talhaanjum #youngstunners #desihiphop #dhh #lyricvideo #reelsindia",
    },
    "departure_lane": {
        "slug": "departure-lane-talha-anjum",
        "title": "Departure Lane — Talha Anjum | 2D AEP Lyric Reel",
        "song_title": "Departure Lane",
        "artist": "Talha Anjum • Umair",
        "render_mode": "2d_aep",
        "youtube_id": "UG6ziVK5ykY",
        "start_sec": 110.0,
        "duration": 30.0,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["fairylight_balcony", "monsoon_window_warmth", "lakeside_twilight_boat"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 3.4, "flag": "2"},
            {"t": 13.0, "flag": "3"},
            {"t": 22.2, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 12.20, "type": "sub_swell", "dur": 0.8, "gain_db": -15},
            {"t": 13.00, "type": "kick_impact", "gain_db": -14},
            {"t": 22.20, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "d1", "start": 0.0, "end": 3.2, "mode": "capsule", "setup": "Sabar ka", "words": ["imtihaan", "na", "le"], "impact_t": 1.2},
            {"id": "d2", "start": 3.2, "end": 6.0, "mode": "mirror", "setup": "Tu mere sabar ka", "impact": "INAAM TOH NAHI", "impact_t": 4.0, "style": "crimson_mirror"},
            {"id": "d3", "start": 6.0, "end": 9.4, "mode": "capsule", "setup": "Chhupa bhi le,", "words": ["kuch", "bata", "hi", "nahi"], "impact_t": 7.2},
            {"id": "d4", "start": 9.4, "end": 12.6, "mode": "capsule", "setup": "Teri marzi mujhpe", "words": ["kar", "ayaan", "hi", "nahi"], "impact_t": 10.6},
            {"id": "d5", "start": 12.6, "end": 15.6, "mode": "mirror", "setup": "Meri jaan, meri jaan", "impact": "YUN NA JA", "impact_t": 13.5, "style": "crimson_mirror"},
            {"id": "d6", "start": 15.6, "end": 18.6, "mode": "capsule", "setup": "Abhi qarz hai", "words": ["tujhpe", "woh", "waada"], "impact_t": 16.6},
            {"id": "d7", "start": 18.6, "end": 21.6, "mode": "capsule", "setup": "Meri jaan mujhe", "words": ["kya", "hi", "pata", "tha"], "impact_t": 19.6},
            {"id": "d8", "start": 21.6, "end": 24.8, "mode": "echo", "setup": "Rang badle yeh", "impact": "KAISE AASMAAN", "impact_t": 22.6, "style": "ivory_echo"},
            {"id": "d9", "start": 24.8, "end": 27.6, "mode": "mirror", "setup": "Meri jaan, meri jaan", "impact": "YUN NA JA", "impact_t": 25.8, "style": "crimson_mirror"},
            {"id": "d10", "start": 27.6, "end": 30.0, "mode": "echo", "setup": "Badlo na tum", "impact": "APNA IRADA", "impact_t": 28.4, "style": "crimson_echo"},
        ],
        "caption": "Abhi qarz hai tujhpe woh waada... meri jaan yun na ja. 🛫🌅\n\nTalha Anjum — Departure Lane (Prod. Umair).\n2D Sunset Anime • AEP Cinema lyric reel.\n\n#departurelane #talhaanjum #umair #desihiphop #dhh #lyricvideo #reelsindia",
    },
    "afsanay": {
        "slug": "afsanay-young-stunners",
        "title": "Afsanay — Young Stunners | Spider-Man Rain Dual-3D",
        "song_title": "Afsanay",
        "artist": "Young Stunners • Talha Anjum • Talhah Yunus",
        "render_mode": "3d_dual",
        "youtube_id": "2WQI83Gbeag",
        "start_sec": 19.8,
        "duration": 19.8,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["sleepless_chair", "skyline_starlight", "cracked_clock"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 2.7, "flag": "2"},
            {"t": 10.2, "flag": "3"},
            {"t": 15.3, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 9.50, "type": "sub_swell", "dur": 0.7, "gain_db": -15},
            {"t": 10.20, "type": "kick_impact", "gain_db": -14},
            {"t": 15.30, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "a1", "start": 0.1, "end": 2.7, "mode": "capsule", "setup": "Afsanay", "words": ["ab", "likhta", "nahi", "hoon"], "impact_t": 1.1},
            {"id": "a2", "start": 2.7, "end": 5.3, "mode": "mirror", "setup": "Main duniya ko", "impact": "DIKHTA NAHI HOON", "impact_t": 3.5, "style": "crimson_mirror"},
            {"id": "a3", "start": 5.3, "end": 8.0, "mode": "capsule", "setup": "Mat pucho main", "words": ["kitna", "sahi", "hoon"], "impact_t": 6.4},
            {"id": "a4", "start": 8.0, "end": 10.2, "mode": "echo", "setup": "Kyun ek jagah", "impact": "TIKTA NAHI HOON", "impact_t": 8.7, "style": "ivory_echo"},
            {"id": "a5", "start": 10.2, "end": 12.7, "mode": "capsule", "setup": "Basar karte hain", "words": ["tere", "dil", "mein"], "impact_t": 11.2},
            {"id": "a6", "start": 12.7, "end": 15.3, "mode": "mirror", "setup": "Asar hai to", "impact": "SHIKWA KARE KYUN", "impact_t": 13.5, "style": "crimson_mirror"},
            {"id": "a7", "start": 15.3, "end": 17.9, "mode": "capsule", "setup": "Zikar hota hai", "words": ["har", "mehfil", "mein"], "impact_t": 16.2},
            {"id": "a8", "start": 17.9, "end": 19.8, "mode": "echo", "setup": "Woh chahte par", "impact": "DIKHTA NAHI HOON", "impact_t": 18.4, "style": "crimson_echo"},
        ],
        "caption": "Main duniya ko dikhta nahi hoon... kyun ek jagah tikta nahi hoon. 🕷️🌧️\n\nComment WALLPAPER to get this Spider-Man rain HD lockscreen in your DM 📲🔥\n\nVisuals: @vynox.lyrics • Afsanay — Young Stunners\n#afsanay #youngstunners #talhaanjum #spidermanedit #dhh #desihiphop #lyricreels #reelsindia",
    },
    "jo_tum_mere_ho": {
        "slug": "jo-tum-mere-ho-anuv-jain",
        "title": "Jo Tum Mere Ho — Anuv Jain | 2D Sunset Lyric Reel",
        "song_title": "Jo Tum Mere Ho",
        "artist": "Anuv Jain",
        "render_mode": "2d_aep",
        "youtube_id": "1LCbt3CcaH8",
        "start_sec": 39.1,
        "duration": 20.6,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["rooftop_golden_hour", "fairylight_balcony", "lakeside_twilight_boat"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 5.3, "flag": "2"},
            {"t": 10.7, "flag": "3"},
            {"t": 15.7, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 9.90, "type": "sub_swell", "dur": 0.7, "gain_db": -16},
            {"t": 10.70, "type": "kick_impact", "gain_db": -15},
            {"t": 15.70, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "jm1", "start": 0.2, "end": 5.3, "mode": "mirror", "setup": "Jo tum", "impact": "MERE HO...", "impact_t": 1.6, "style": "crimson_mirror"},
            {"id": "jm2", "start": 5.3, "end": 10.7, "mode": "capsule", "setup": "Toh main kuchh nahin", "words": ["maangoon", "duniya", "se..."], "impact_t": 6.8},
            {"id": "jm3", "start": 10.7, "end": 15.7, "mode": "echo", "setup": "Aur tum ho", "impact": "HI NAHIN...", "impact_t": 12.2, "style": "ivory_echo"},
            {"id": "jm4", "start": 15.7, "end": 20.6, "mode": "mirror", "setup": "Toh main jeena nahin chaahoon", "impact": "DUNIYA MEIN...", "impact_t": 17.5, "style": "crimson_mirror"},
        ],
        "caption": "Jo tum mere ho, toh main kuchh nahin maangoon duniya se... 🌅🎸✨\n\nComment WALLPAPER for these 2D Sunset Anime lockscreens in your DM 📲💛\n\nVisuals: @vynox.lyrics • Jo Tum Mere Ho — Anuv Jain\n#jotummereho #anuvjain #2danime #sunsetlyrics #indieindia #lyricreels #reelsindia",
    },
    "haseen": {
        "slug": "haseen-talwiinder",
        "title": "Haseen — Talwiinder | Dark 3D Lyric Reel",
        "song_title": "Haseen",
        "artist": "Talwiinder • NDS • Rippy",
        "render_mode": "3d_dual",
        "youtube_id": "IltsOcCj1Ak",
        "start_sec": 65.2,
        "duration": 20.2,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "scenes": ["sleepless_chair", "diverging_roads", "burning_palm"],
        "loop_steps": [
            {"t": 0.0, "flag": "1"},
            {"t": 5.8, "flag": "2"},
            {"t": 11.1, "flag": "3"},
            {"t": 16.9, "flag": "4"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 10.30, "type": "sub_swell", "dur": 0.7, "gain_db": -15},
            {"t": 11.10, "type": "kick_impact", "gain_db": -14},
            {"t": 16.90, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "h1", "start": 0.2, "end": 3.1, "mode": "mirror", "setup": "Tu haseen, tera naam", "impact": "HASEEN AE", "impact_t": 1.4, "style": "crimson_mirror"},
            {"id": "h2", "start": 3.1, "end": 5.8, "mode": "capsule", "setup": "Tere ishq da", "words": ["jaam", "haseen", "ae"], "impact_t": 4.2},
            {"id": "h3", "start": 5.8, "end": 8.3, "mode": "capsule", "setup": "Eh bematlabi", "words": ["zindagi..."], "impact_t": 6.8},
            {"id": "h4", "start": 8.3, "end": 11.1, "mode": "echo", "setup": "Jadon di tere naam", "impact": "HASEEN AE", "impact_t": 9.3, "style": "ivory_echo"},
            {"id": "h5", "start": 11.1, "end": 14.1, "mode": "capsule", "setup": "Tere ishq da", "words": ["jaam", "haseen", "ae"], "impact_t": 12.2},
            {"id": "h6", "start": 14.1, "end": 16.9, "mode": "mirror", "setup": "Subah haseen,", "impact": "MERI SHAAM HASEEN AE", "impact_t": 15.1, "style": "crimson_mirror"},
            {"id": "h7", "start": 16.9, "end": 20.2, "mode": "echo", "setup": "Jadon di tere naam", "impact": "HASEEN AE...", "impact_t": 18.4, "style": "crimson_echo"},
        ],
        "caption": "Subah haseen, meri shaam haseen ae... jadon di tere naam haseen ae. 🥀🕯️\n\nComment WALLPAPER to get the Dark 3D neon frames in your DM 📲🖤\n\nVisuals: @vynox.lyrics • Haseen — Talwiinder\n#haseen #talwiinder #punjabisongs #3dlyrics #dhh #indieindia #lyricreels #reelsindia",
    },
}


# ---------- Easing & Physics (@getkeyframes Illusion of Life) ----------
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def cubic_bezier(t: float, p1x: float, p1y: float, p2x: float, p2y: float) -> float:
    t = clamp(t, 0.0, 1.0)
    u = t
    for _ in range(6):
        inv = 1.0 - u
        x = 3 * inv * inv * u * p1x + 3 * inv * u * u * p2x + u * u * u
        dx = 3 * inv * inv * p1x + 6 * inv * u * (p2x - p1x) + 3 * u * u * (1 - p2x)
        if abs(dx) < 1e-6:
            break
        u = clamp(u - (x - t) / dx, 0.0, 1.0)
    inv = 1.0 - u
    return 3 * inv * inv * u * p1y + 3 * inv * u * u * p2y + u * u * u


def arrive_ease(t: float) -> float:
    return cubic_bezier(t, 0.16, 1.0, 0.30, 1.0)


def leave_ease(t: float) -> float:
    return cubic_bezier(t, 0.70, 0.0, 0.84, 0.0)


def overshoot_scale(dt: float, ant_dur: float = 0.09, snap_dur: float = 0.24) -> float:
    if dt < 0.0:
        p = clamp(1.0 + dt / ant_dur, 0.0, 1.0)
        return 1.0 - 0.07 * math.sin(p * math.pi * 0.5)
    p = clamp(dt / snap_dur, 0.0, 1.0)
    if p < 0.55:
        return 0.93 + 0.12 * arrive_ease(p / 0.55)
    return 1.05 - 0.05 * arrive_ease((p - 0.55) / 0.45)


# ---------- Audio Master & SFX ----------
def download_and_trim_audio(youtube_id: str, start_sec: float, duration: float, out_wav: Path):
    if out_wav.exists() and out_wav.stat().st_size > 100_000:
        return
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        raw_tpl = str(Path(td) / "full.%(ext)s")
        subprocess.run(
            ["yt-dlp", "-x", "--audio-format", "wav", "-o", raw_tpl, f"https://www.youtube.com/watch?v={youtube_id}"],
            check=True,
        )
        full_wav = Path(td) / "full.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(start_sec), "-t", str(duration), "-i", str(full_wav), str(out_wav)],
            check=True,
            capture_output=True,
        )


def build_weighted_audio(raw_wav: Path, out_wav: Path, sfx_cues: list[dict]):
    with wave.open(str(raw_wav), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())

    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    audio = audio.reshape(-1, nch) if nch > 1 else audio[:, None]

    fi = min(len(audio), int(sr * 0.18))
    fo = min(len(audio), int(sr * 0.50))
    audio[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    audio[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    rng = np.random.default_rng(13)
    for cue in sfx_cues:
        ct = cue["type"]
        if ct == "bulb_click":
            n = int(sr * 0.14)
            t = np.arange(n) / sr
            sig = np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 95) * 0.45 + np.sin(2 * np.pi * 110 * t) * np.exp(-t * 18) * 0.35
        elif ct == "sub_swell":
            dur = float(cue.get("dur", 0.9))
            n = int(sr * dur)
            t = np.arange(n) / sr
            freq = 46.0 + 92.0 * (t / dur) ** 1.5
            sig = (np.sin(2 * np.pi * np.cumsum(freq) / sr) * 0.55 + rng.normal(0, 0.1, n) * 0.45) * ((t / dur) ** 2.3)
        elif ct == "kick_impact":
            n = int(sr * 0.28)
            t = np.arange(n) / sr
            freq = 42.0 + 88.0 * np.exp(-t * 28)
            sig = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 14) * 0.85
        else:
            n = int(sr * 0.08)
            t = np.arange(n) / sr
            sig = (np.sin(2 * np.pi * 2400 * t) * 0.5 + np.sin(2 * np.pi * 920 * t) * 0.5) * np.exp(-t * 75)

        gain = 10 ** (float(cue.get("gain_db", -16.0)) / 20.0)
        sig = (sig * gain).astype(np.float32)
        s0 = int(float(cue["t"]) * sr)
        s1 = min(len(audio), s0 + len(sig))
        if s1 > s0:
            audio[s0:s1] += sig[: s1 - s0, None]

    pk = float(np.max(np.abs(audio)))
    if pk > 0.96:
        audio *= 0.96 / pk

    pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(audio.shape[1])
        wf.setsampwidth(sw)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def load_beat_envelope(wav_path: Path, fps: int, total_frames: int) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    env = np.zeros(total_frames, dtype=np.float32)
    win = max(1, int(sr / fps))
    for i in range(total_frames):
        s, e = i * win, min(len(data), (i + 1) * win)
        if e > s:
            env[i] = float(np.sqrt(np.mean(data[s:e] ** 2)))
    mx = max(1e-4, float(np.max(env)))
    env = np.clip(env / mx, 0.0, 1.0)
    for i in range(1, total_frames):
        env[i] = max(env[i], env[i - 1] * 0.78)
    return env


# ---------- Multi-Scene Symbolic Artwork Plates for Engine A + Engine B ----------
def render_scene_plate(out_png: Path, scene_name: str = "sleepless_chair"):
    """Generates distinct high-contrast dark obsidian-crimson symbolic art plates."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # Obsidian base + centered lower/mid focal radial atmosphere (keeps top caption sky dark & crisp)
    ctx.set_source_rgb(0.015, 0.008, 0.012)
    ctx.paint()
    rg = cairo.RadialGradient(W * 0.5, H * 0.64, 30, W * 0.5, H * 0.64, 760)
    rg.add_color_stop_rgba(0.0, 0.56, 0.09, 0.12, 0.92)
    rg.add_color_stop_rgba(0.45, 0.22, 0.03, 0.04, 0.55)
    rg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(rg)
    ctx.paint()

    if scene_name == "sleepless_chair":
        ctx.set_source_rgba(0.06, 0.03, 0.04, 0.92)
        ctx.rectangle(W * 0.24, 720, W * 0.52, 740)
        ctx.fill()
        ctx.set_source_rgba(0.85, 0.16, 0.20, 0.48)
        ctx.set_line_width(3.0)
        ctx.rectangle(W * 0.24, 720, W * 0.52, 740)
        ctx.stroke()

        ctx.save()
        ctx.translate(W * 0.5, 1540)
        ctx.set_source_rgb(0.015, 0.008, 0.01)
        ctx.rectangle(-135, -340, 18, 340)
        ctx.rectangle(-120, -165, 215, 18)
        ctx.rectangle(76, -155, 16, 155)
        ctx.fill()
        ctx.move_to(-105, -165)
        ctx.curve_to(-110, -270, -55, -355, 18, -352)
        ctx.curve_to(68, -348, 95, -270, 92, -172)
        ctx.line_to(116, -152)
        ctx.line_to(122, 0)
        ctx.line_to(86, 0)
        ctx.line_to(80, -135)
        ctx.line_to(-105, -150)
        ctx.close_path()
        ctx.fill()
        ctx.arc(48, -376, 42, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(0.96, 0.18, 0.22, 0.95)
        ctx.set_line_width(4.5)
        ctx.arc(48, -376, 42.5, math.radians(-145), math.radians(15))
        ctx.stroke()
        ctx.move_to(-100, -178)
        ctx.curve_to(-104, -275, -52, -354, 18, -351)
        ctx.stroke()
        ctx.restore()

    elif scene_name == "cracked_clock":
        cx, cy, r = W * 0.5, 1180.0, 270.0
        corona = cairo.RadialGradient(cx, cy, r * 0.72, cx, cy, r * 1.55)
        corona.add_color_stop_rgba(0.0, 0.92, 0.14, 0.16, 0.60)
        corona.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.set_source(corona)
        ctx.arc(cx, cy, r * 1.55, 0, 2 * math.pi)
        ctx.fill()

        face = cairo.RadialGradient(cx - 12, cy + 16, 12, cx, cy, r)
        face.add_color_stop_rgba(0.0, 1.0, 0.95, 0.88, 0.98)
        face.add_color_stop_rgba(0.68, 0.90, 0.78, 0.72, 0.95)
        face.add_color_stop_rgba(1.0, 0.50, 0.20, 0.18, 0.95)
        ctx.set_source(face)
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.fill()

        ctx.set_source_rgba(0.76, 0.12, 0.14, 0.98)
        ctx.set_line_width(10.0)
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.stroke()
        for idx in range(60):
            ang = math.radians(idx * 6.0 - 90.0)
            is_hr = (idx % 5 == 0)
            r0 = r - (26 if is_hr else 14)
            ctx.set_source_rgba(0.28, 0.06, 0.06, 0.9)
            ctx.set_line_width(4.5 if is_hr else 1.8)
            ctx.move_to(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
            ctx.line_to(cx + math.cos(ang) * (r - 6), cy + math.sin(ang) * (r - 6))
            ctx.stroke()

        # Hands & hairline fracture
        ctx.set_source_rgba(0.62, 0.06, 0.08, 0.96)
        ctx.set_line_width(11.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx, cy)
        ctx.line_to(cx - 58, cy - 118)
        ctx.stroke()
        ctx.set_line_width(7.5)
        ctx.move_to(cx, cy)
        ctx.line_to(cx + 150, cy - 95)
        ctx.stroke()
        ctx.set_source_rgba(1.0, 0.98, 0.96, 0.62)
        ctx.set_line_width(2.0)
        ctx.move_to(cx + 22, cy - 230)
        ctx.line_to(cx - 10, cy + 8)
        ctx.line_to(cx + 148, cy + 122)
        ctx.stroke()

    elif scene_name == "diverging_roads":
        cx, hy = W * 0.5, 920.0
        for sign in (-1.0, 1.0):
            ctx.move_to(cx, hy)
            ctx.curve_to(cx + sign * 85, hy + 250, cx + sign * 250, hy + 560, cx + sign * 490, H + 30)
            ctx.line_to(cx + sign * 220, H + 30)
            ctx.curve_to(cx + sign * 115, hy + 530, cx + sign * 30, hy + 250, cx, hy)
            ctx.close_path()
            g = cairo.LinearGradient(cx, hy, cx + sign * 360, H)
            g.add_color_stop_rgba(0.0, 0.78, 0.10, 0.14, 0.42)
            g.add_color_stop_rgba(1.0, 0.10, 0.01, 0.02, 0.08)
            ctx.set_source(g)
            ctx.fill()
            ctx.set_source_rgba(0.95, 0.22, 0.25, 0.85)
            ctx.set_line_width(3.4)
            ctx.move_to(cx, hy)
            ctx.curve_to(cx + sign * 85, hy + 250, cx + sign * 250, hy + 560, cx + sign * 490, H + 30)
            ctx.stroke()

        # Lone standing silhouette at the fork
        fx, fy = cx, hy + 210
        ctx.set_source_rgb(0.02, 0.01, 0.01)
        ctx.arc(fx, fy - 92, 22, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(fx - 32, fy - 62)
        ctx.curve_to(fx - 38, fy - 18, fx - 26, fy + 24, fx - 18, fy + 58)
        ctx.line_to(fx + 18, fy + 58)
        ctx.curve_to(fx + 26, fy + 24, fx + 38, fy - 18, fx + 32, fy - 62)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgba(0.96, 0.20, 0.24, 0.95)
        ctx.set_line_width(3.2)
        ctx.arc(fx, fy - 92, 22.5, math.radians(-165), math.radians(-15))
        ctx.stroke()

    elif scene_name == "courtyard_lantern":
        cx = W * 0.5
        # Pointed Mughal/heritage arch
        ctx.set_source_rgba(0.05, 0.02, 0.03, 0.95)
        ctx.move_to(cx - 270, 1680)
        ctx.line_to(cx - 270, 1020)
        ctx.curve_to(cx - 270, 820, cx - 120, 720, cx, 660)
        ctx.curve_to(cx + 120, 720, cx + 270, 820, cx + 270, 1020)
        ctx.line_to(cx + 270, 1680)
        ctx.close_path()
        ctx.fill_preserve()
        ctx.set_source_rgba(0.88, 0.18, 0.20, 0.62)
        ctx.set_line_width(3.5)
        ctx.stroke()

        # Swinging lantern core
        lx, ly = cx, 980.0
        ctx.set_source_rgba(0.75, 0.55, 0.45, 0.7)
        ctx.set_line_width(2.5)
        ctx.move_to(cx, 665)
        ctx.line_to(lx, ly - 30)
        ctx.stroke()
        lg = cairo.RadialGradient(lx, ly, 8, lx, ly, 290)
        lg.add_color_stop_rgba(0.0, 1.0, 0.88, 0.68, 0.98)
        lg.add_color_stop_rgba(0.35, 0.92, 0.20, 0.16, 0.62)
        lg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.set_source(lg)
        ctx.arc(lx, ly, 290, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgb(1.0, 0.94, 0.82)
        ctx.rectangle(lx - 18, ly - 26, 36, 52)
        ctx.fill()

    elif scene_name == "prayer_kneel":
        cx, floor_y = W * 0.5, 1520.0
        # Diagonal volumetric light shaft from upper-right
        beam = cairo.LinearGradient(W * 0.85, 620, cx - 80, floor_y + 120)
        beam.add_color_stop_rgba(0.0, 0.96, 0.34, 0.28, 0.38)
        beam.add_color_stop_rgba(0.65, 0.72, 0.08, 0.10, 0.18)
        beam.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.move_to(W * 0.72, 600)
        ctx.line_to(W + 40, 740)
        ctx.line_to(cx + 220, floor_y + 120)
        ctx.line_to(cx - 280, floor_y + 120)
        ctx.close_path()
        ctx.set_source(beam)
        ctx.fill()

        # Kneeling figure silhouette bowed in prayer
        ctx.set_source_rgb(0.015, 0.008, 0.01)
        ctx.move_to(cx - 110, floor_y)
        ctx.line_to(cx + 95, floor_y)
        ctx.curve_to(cx + 105, floor_y - 60, cx + 65, floor_y - 125, cx + 10, floor_y - 155)
        ctx.curve_to(cx - 55, floor_y - 185, cx - 100, floor_y - 110, cx - 110, floor_y)
        ctx.close_path()
        ctx.fill()
        ctx.arc(cx + 42, floor_y - 188, 38, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(0.96, 0.22, 0.26, 0.95)
        ctx.set_line_width(4.0)
        ctx.arc(cx + 42, floor_y - 188, 38.5, math.radians(-115), math.radians(35))
        ctx.stroke()

    elif scene_name == "burning_palm":
        cx, cy = W * 0.5, 1260.0
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx - 64, cy + 265)
        ctx.curve_to(cx - 72, cy + 170, cx - 96, cy + 108, cx - 102, cy + 62)
        ctx.curve_to(cx - 148, cy + 38, cx - 188, cy + 4, cx - 178, cy - 16)
        ctx.curve_to(cx - 168, cy - 36, cx - 134, cy - 18, cx - 96, cy + 10)
        ctx.curve_to(cx - 98, cy - 75, cx - 96, cy - 172, cx - 82, cy - 196)
        ctx.curve_to(cx - 66, cy - 208, cx - 50, cy - 196, cx - 48, cy - 42)
        ctx.curve_to(cx - 38, cy - 125, cx - 30, cy - 224, cx - 8, cy - 238)
        ctx.curve_to(cx + 12, cy - 246, cx + 26, cy - 228, cx + 26, cy - 36)
        ctx.curve_to(cx + 40, cy - 115, cx + 52, cy - 200, cx + 70, cy - 208)
        ctx.curve_to(cx + 88, cy - 210, cx + 96, cy - 190, cx + 82, cy - 18)
        ctx.curve_to(cx + 102, cy - 82, cx + 116, cy - 138, cx + 132, cy - 142)
        ctx.curve_to(cx + 150, cy - 142, cx + 154, cy - 114, cx + 102, cy + 68)
        ctx.curve_to(cx + 96, cy + 125, cx + 76, cy + 185, cx + 68, cy + 265)
        ctx.close_path()
        ctx.set_source_rgba(0.03, 0.01, 0.01, 0.96)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.94, 0.18, 0.22, 0.95)
        ctx.set_line_width(3.6)
        ctx.stroke()
        ctx.set_source_rgba(1.0, 0.78, 0.62, 0.85)
        ctx.set_line_width(3.0)
        ctx.move_to(cx - 64, cy + 10)
        ctx.curve_to(cx - 10, cy + 32, cx + 45, cy + 12, cx + 82, cy - 8)
        ctx.stroke()
        rng = np.random.default_rng(19)
        for _ in range(38):
            ex = cx + rng.uniform(-125, 125)
            ey = cy - rng.uniform(-40, 290)
            ctx.set_source_rgba(1.0, rng.uniform(0.32, 0.72), 0.20, rng.uniform(0.45, 0.92))
            ctx.arc(ex, ey, rng.uniform(2.4, 6.0), 0, 2 * math.pi)
            ctx.fill()

    elif scene_name == "moonlit_arch":
        cx, my = W * 0.5, 1020.0
        mg = cairo.RadialGradient(cx, my, 20, cx, my, 360)
        mg.add_color_stop_rgba(0.0, 1.0, 0.84, 0.78, 0.92)
        mg.add_color_stop_rgba(0.42, 0.88, 0.16, 0.20, 0.45)
        mg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.set_source(mg)
        ctx.arc(cx, my, 360, 0, 2 * math.pi)
        ctx.fill()
        # Luminous full/crescent moon disc
        ctx.set_source_rgba(1.0, 0.92, 0.86, 0.96)
        ctx.arc(cx, my, 128, 0, 2 * math.pi)
        ctx.fill()
        # Foreground window balcony bar + standing silhouette looking up
        ctx.set_source_rgb(0.015, 0.008, 0.01)
        ctx.rectangle(0, 1460, W, 460)
        ctx.fill()
        ctx.arc(cx - 70, 1295, 32, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(cx - 112, 1335)
        ctx.curve_to(cx - 118, 1400, cx - 102, 1460, cx - 102, 1465)
        ctx.line_to(cx - 38, 1465)
        ctx.curve_to(cx - 38, 1460, cx - 22, 1400, cx - 28, 1335)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.20, 0.24, 0.92)
        ctx.set_line_width(3.4)
        ctx.arc(cx - 70, 1295, 32.5, math.radians(-165), math.radians(-15))
        ctx.stroke()

    elif scene_name == "horizon_bridge":
        cx, by = W * 0.5, 1380.0
        # Glowing horizon band
        hg = cairo.LinearGradient(0, by - 260, 0, by)
        hg.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
        hg.add_color_stop_rgba(1.0, 0.88, 0.14, 0.18, 0.42)
        ctx.set_source(hg)
        ctx.rectangle(0, by - 260, W, 260)
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.22, 0.26, 0.75)
        ctx.set_line_width(3.0)
        ctx.move_to(40, by)
        ctx.line_to(W - 40, by)
        ctx.stroke()
        # Two separated silhouettes facing each other across empty space
        for sx, tilt in [(cx - 210, 1.0), (cx + 210, -1.0)]:
            ctx.set_source_rgb(0.015, 0.008, 0.01)
            ctx.arc(sx, by - 195, 28, 0, 2 * math.pi)
            ctx.fill()
            ctx.move_to(sx - 38, by - 158)
            ctx.line_to(sx + 38, by - 158)
            ctx.line_to(sx + 26, by)
            ctx.line_to(sx - 26, by)
            ctx.close_path()
            ctx.fill()
            ctx.set_source_rgba(0.96, 0.20, 0.24, 0.92)
            ctx.set_line_width(3.2)
            ctx.arc(sx, by - 195, 28.5, math.radians(-145 if tilt > 0 else -195), math.radians(15 if tilt > 0 else -35))
            ctx.stroke()

    else:  # skyline_starlight
        floor_y = 1480.0
        rng = np.random.default_rng(77)
        x = 60
        while x < W - 60:
            bw = int(rng.integers(58, 125))
            bh = int(rng.integers(150, 410))
            ctx.set_source_rgba(0.03, 0.015, 0.02, 0.90)
            ctx.rectangle(x, floor_y - bh, bw - 8, bh)
            ctx.fill()
            for _ in range(int(rng.integers(2, 6))):
                wx = x + int(rng.integers(12, max(16, bw - 22)))
                wy = floor_y - int(rng.integers(24, bh - 18))
                ctx.set_source_rgba(0.95, 0.44, 0.38, rng.uniform(0.32, 0.72))
                ctx.rectangle(wx, wy, 7, 9)
                ctx.fill()
            x += bw
        cx = W * 0.5
        ctx.set_source_rgb(0.015, 0.008, 0.01)
        ctx.arc(cx, floor_y - 236, 28, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(cx - 42, floor_y - 198)
        ctx.line_to(cx + 42, floor_y - 198)
        ctx.line_to(cx + 28, floor_y)
        ctx.line_to(cx - 28, floor_y)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgba(0.96, 0.18, 0.22, 0.94)
        ctx.set_line_width(3.2)
        ctx.arc(cx, floor_y - 236, 28.5, math.radians(-165), math.radians(-15))
        ctx.stroke()

    surface.write_to_png(str(out_png))
    return out_png


def render_2d_scene_plate(out_png: Path, scene_name: str = "rooftop_golden_hour") -> np.ndarray:
    """Renders warm painterly 2D atmospheric illustrations (old AEP aesthetic) for 2d_aep lyric reels."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # Distinct warm painterly dusk / twilight sky palette
    palettes = {
        "rooftop_golden_hour": ((0.06, 0.04, 0.12), (0.38, 0.14, 0.22), (0.94, 0.56, 0.24), (1.0, 0.84, 0.48)),
        "lakeside_twilight_boat": ((0.03, 0.06, 0.15), (0.14, 0.16, 0.34), (0.64, 0.28, 0.36), (0.98, 0.68, 0.44)),
        "fairylight_balcony": ((0.05, 0.03, 0.10), (0.22, 0.10, 0.24), (0.76, 0.36, 0.28), (1.0, 0.80, 0.46)),
        "monsoon_window_warmth": ((0.03, 0.07, 0.14), (0.10, 0.20, 0.30), (0.28, 0.44, 0.52), (0.98, 0.78, 0.50)),
    }
    c0, c1, c2, c3 = palettes.get(scene_name, palettes["rooftop_golden_hour"])

    sky = cairo.LinearGradient(0, 0, 0, H)
    sky.add_color_stop_rgb(0.0, *c0)
    sky.add_color_stop_rgb(0.45, *c1)
    sky.add_color_stop_rgb(0.78, *c2)
    sky.add_color_stop_rgb(1.0, c0[0] * 0.6, c0[1] * 0.6, c0[2] * 0.6)
    ctx.set_source(sky)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    # Soft painterly stars & twilight bokeh particles
    rng = np.random.default_rng(abs(hash(scene_name)) % 10000)
    for _ in range(55):
        bx, by = rng.uniform(40, W - 40), rng.uniform(60, 1280)
        br = rng.uniform(1.5, 4.2) if by < 650 else rng.uniform(4.0, 18.0)
        ba = rng.uniform(0.12, 0.45) if br > 5 else rng.uniform(0.35, 0.85)
        ctx.set_source_rgba(c3[0], c3[1], c3[2], ba)
        ctx.arc(bx, by, br, 0, 2 * math.pi)
        ctx.fill()

    # Warm sun / moon glow orb behind focal horizon
    orb_x, orb_y = W * 0.5, 1090.0
    og = cairo.RadialGradient(orb_x, orb_y, 20, orb_x, orb_y, 440)
    og.add_color_stop_rgba(0.0, 1.0, 0.94, 0.78, 0.92)
    og.add_color_stop_rgba(0.28, c3[0], c3[1], c3[2], 0.55)
    og.add_color_stop_rgba(0.65, c2[0], c2[1], c2[2], 0.20)
    og.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(og)
    ctx.arc(orb_x, orb_y, 440, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(1.0, 0.95, 0.84, 0.92)
    ctx.arc(orb_x, orb_y, 118, 0, 2 * math.pi)
    ctx.fill()

    # Scene-specific 2D foreground storytelling composition
    if scene_name == "rooftop_golden_hour":
        # Distant city ridge + foreground parapet ledge with lone acoustic silhouette
        ctx.set_source_rgba(0.08, 0.04, 0.09, 0.85)
        for bx in range(0, W, 88):
            bh = rng.uniform(80, 220)
            ctx.rectangle(bx, 1375 - bh, 82, bh + 40)
            ctx.fill()
        ctx.set_source_rgb(0.04, 0.02, 0.05)
        ctx.rectangle(0, 1410, W, H - 1410)
        ctx.fill()
        # Silhouette sitting gazing at dusk
        ctx.arc(orb_x - 36, 1235, 34, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(orb_x - 86, 1280)
        ctx.curve_to(orb_x - 76, 1345, orb_x - 70, 1410, orb_x - 70, 1415)
        ctx.line_to(orb_x + 12, 1415)
        ctx.curve_to(orb_x + 12, 1350, orb_x - 4, 1280, orb_x - 16, 1272)
        ctx.close_path()
        ctx.fill()

    elif scene_name == "lakeside_twilight_boat":
        # Reflective shimmer water + silhouette sailboat drifting
        wg = cairo.LinearGradient(0, 1210, 0, H)
        wg.add_color_stop_rgb(0.0, c2[0] * 0.5, c2[1] * 0.5, c2[2] * 0.65)
        wg.add_color_stop_rgb(1.0, 0.02, 0.02, 0.06)
        ctx.set_source(wg)
        ctx.rectangle(0, 1210, W, H - 1210)
        ctx.fill()
        for ry in range(1225, 1680, 18):
            rw = max(24, 240 - abs(ry - 1260) * 0.5)
            ctx.set_source_rgba(1.0, 0.82, 0.56, 0.24)
            ctx.rectangle(orb_x - rw * 0.5 + rng.uniform(-16, 16), ry, rw, 3)
            ctx.fill()
        ctx.set_source_rgb(0.02, 0.02, 0.04)
        ctx.move_to(orb_x - 140, 1315)
        ctx.line_to(orb_x + 140, 1315)
        ctx.line_to(orb_x + 95, 1365)
        ctx.line_to(orb_x - 95, 1365)
        ctx.close_path()
        ctx.fill()
        ctx.arc(orb_x - 24, 1245, 24, 0, 2 * math.pi)
        ctx.fill()
        ctx.rectangle(orb_x - 42, 1272, 36, 46)
        ctx.fill()

    elif scene_name == "fairylight_balcony":
        # String of warm fairy lights arching above railing + couple/silhouette
        ctx.set_source_rgb(0.03, 0.02, 0.05)
        ctx.rectangle(0, 1430, W, H - 1430)
        ctx.fill()
        ctx.set_source_rgba(0.18, 0.12, 0.22, 0.85)
        ctx.set_line_width(4.0)
        ctx.move_to(0, 810)
        ctx.curve_to(W * 0.35, 920, W * 0.65, 920, W, 810)
        ctx.stroke()
        for t_s in np.linspace(0.06, 0.94, 14):
            fx = W * t_s
            fy = 810 + 82 * math.sin(math.pi * t_s)
            fg = cairo.RadialGradient(fx, fy, 2, fx, fy, 34)
            fg.add_color_stop_rgba(0.0, 1.0, 0.94, 0.72, 0.95)
            fg.add_color_stop_rgba(1.0, 1.0, 0.64, 0.24, 0.0)
            ctx.set_source(fg)
            ctx.arc(fx, fy, 34, 0, 2 * math.pi)
            ctx.fill()
        ctx.set_source_rgb(0.02, 0.015, 0.04)
        ctx.arc(orb_x, 1255, 34, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(orb_x - 46, 1300)
        ctx.line_to(orb_x + 46, 1300)
        ctx.line_to(orb_x + 34, 1430)
        ctx.line_to(orb_x - 34, 1430)
        ctx.close_path()
        ctx.fill()

    else:  # monsoon_window_warmth
        # Soft painted arched window frame with rain streaks & warm candlelight sill
        ctx.set_source_rgba(0.75, 0.86, 0.96, 0.16)
        ctx.set_line_width(2.0)
        for _ in range(90):
            rx, ry = rng.uniform(140, W - 140), rng.uniform(650, 1450)
            ctx.move_to(rx, ry)
            ctx.line_to(rx - 14, ry + rng.uniform(35, 75))
            ctx.stroke()
        ctx.set_source_rgba(0.02, 0.03, 0.06, 0.94)
        ctx.rectangle(0, 1450, W, H - 1450)
        ctx.fill()
        ctx.set_source_rgba(c3[0], c3[1], c3[2], 0.82)
        ctx.set_line_width(4.0)
        ctx.move_to(140, 1450)
        ctx.line_to(140, 880)
        ctx.curve_to(140, 620, W - 140, 620, W - 140, 880)
        ctx.line_to(W - 140, 1450)
        ctx.stroke()

    surface.write_to_png(str(out_png))
    buf = np.frombuffer(surface.get_data(), dtype=np.uint8).reshape((H, W, 4)).copy()
    return cv2.cvtColor(buf, cv2.COLOR_BGRA2RGB)


def load_custom_scene_plate(proj_dir: Path, scene_idx: int) -> np.ndarray | None:
    """Loads custom 9:16 artwork from scenes/scene_{idx}.* and center-crops/resizes to 1080x1920 RGB."""
    for ext in (".jpg", ".jpeg", ".png"):
        cand = proj_dir / "scenes" / f"scene_{scene_idx}{ext}"
        if cand.exists():
            bgr = cv2.imread(str(cand))
            if bgr is not None:
                h0, w0 = bgr.shape[:2]
                target_ar = W / H
                cur_ar = w0 / h0
                if cur_ar > target_ar:
                    nw = int(h0 * target_ar)
                    x0 = (w0 - nw) // 2
                    bgr = bgr[:, x0:x0 + nw]
                elif cur_ar < target_ar:
                    nh = int(w0 / target_ar)
                    y0 = (h0 - nh) // 2
                    bgr = bgr[y0:y0 + nh, :]
                resized = cv2.resize(bgr, (W, H), interpolation=cv2.INTER_LANCZOS4)
                return cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    return None


def load_or_render_2d_plate(proj_dir: Path, out_png: Path, scene_name: str, scene_idx: int) -> np.ndarray:
    """Loads illustrated 9:16 2D anime sunset artwork from scenes/scene_{idx}.* when present, else falls back to Cairo plate."""
    custom = load_custom_scene_plate(proj_dir, scene_idx)
    if custom is not None:
        return custom
    return render_2d_scene_plate(out_png, scene_name)


def load_or_render_3d_plate(proj_dir: Path, out_png: Path, scene_name: str, scene_idx: int) -> Path:
    """Loads custom 9:16 3D artwork from scenes/scene_{idx}.* into out_png when present, else renders Cairo 3D plate."""
    custom = load_custom_scene_plate(proj_dir, scene_idx)
    if custom is not None:
        Image.fromarray(custom).save(out_png)
        return out_png
    return render_scene_plate(out_png, scene_name)


def sample_2d_ken_burns(img_rgb: np.ndarray, t_rel: float, span: float, dir_sign: int = 1) -> np.ndarray:
    """Smooth sub-pixel 2D Ken Burns camera pan + zoom without 3D mesh warping."""
    p = clamp(t_rel / max(0.5, span), 0.0, 1.0)
    scale = 1.0 + 0.075 * arrive_ease(p)
    crop_w, crop_h = int(W / scale), int(H / scale)
    dx = int((W - crop_w) * (0.5 + 0.25 * dir_sign * (p - 0.5)))
    dy = int((H - crop_h) * (0.5 - 0.15 * (p - 0.5)))
    dx = max(0, min(W - crop_w, dx))
    dy = max(0, min(H - crop_h, dy))
    crop = img_rgb[dy:dy + crop_h, dx:dx + crop_w]
    return cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)


# ---------- Video Loop Sampling & HUD/Lyric Compositing ----------
def read_clip_frames(mp4_path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()
    return frames


def sample_pingpong(frames: list[np.ndarray], idx: int) -> np.ndarray:
    n = len(frames)
    if n <= 1:
        return frames[0]
    cycle = 2 * (n - 1)
    pos = idx % cycle
    if pos >= n:
        pos = cycle - pos
    return frames[pos]


def render_lyric_overlay(base_rgb: np.ndarray, t: float, dur: float, track: dict, fonts: dict, theme: str = "3d_crimson") -> np.ndarray:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    is_2d = theme == "2d_amber"
    accent_rgb = (255, 198, 108) if is_2d else (242, 34, 42)
    border_rgb = (255, 206, 128) if is_2d else (235, 38, 46)

    # Active lyric beat
    for beat in track["beats"]:
        s, e, it = beat["start"], beat["end"], beat["impact_t"]
        if not (s <= t <= e):
            continue
        enter_p = arrive_ease(clamp((t - s) / 0.25, 0.0, 1.0))
        exit_p = leave_ease(clamp((t - (e - 0.16)) / 0.16, 0.0, 1.0))
        vis = enter_p * (1.0 - exit_p)
        if vis <= 0.02:
            break

        mode = beat["mode"]
        setup_txt = beat.get("setup", "")
        if setup_txt:
            sf = fonts["serif_sm"] if len(setup_txt) > 18 else fonts["serif_lg"]
            sbb = draw.textbbox((0, 0), setup_txt, font=sf)
            sw = sbb[2] - sbb[0]
            dy = int((1.0 - enter_p) * 20)
            setup_y = (256 if mode == "capsule" else 275) + dy
            if is_2d:
                draw.text(
                    ((W - sw) // 2, setup_y),
                    setup_txt,
                    font=sf,
                    fill=(255, 252, 246, int(248 * vis)),
                    stroke_width=3,
                    stroke_fill=(24, 12, 18, int(218 * vis)),
                )
            else:
                draw.text(((W - sw) // 2, setup_y), setup_txt, font=sf, fill=(244, 236, 228, int(235 * vis)))

        if mode == "capsule":
            # UPPER-ONLY centered active word-highlight capsule with symmetrical padding & max-width guard
            words = beat["words"]
            elapsed = max(0.0, t - it)
            span = max(0.25, e - it - 0.10)
            active_idx = min(len(words) - 1, int((elapsed / span) * len(words)))
            word_pad_x = 18
            gap = 16
            pill_font = fonts["pill_word"]
            boxes = []
            tot_w = 0
            max_h = 0
            for w in words:
                bb = draw.textbbox((0, 0), w, font=pill_font)
                ww, wh = bb[2] - bb[0], bb[3] - bb[1]
                boxes.append((w, ww, wh, bb[0], bb[1]))
                tot_w += ww + word_pad_x * 2
                max_h = max(max_h, wh)
            tot_w += gap * (len(words) - 1)

            # Shrink typography cleanly if > 880px so capsule never touches screen edges
            if tot_w > 880:
                pill_font = fonts["pill_sm"]
                boxes = []
                tot_w = 0
                max_h = 0
                word_pad_x = 14
                gap = 12
                for w in words:
                    bb = draw.textbbox((0, 0), w, font=pill_font)
                    ww, wh = bb[2] - bb[0], bb[3] - bb[1]
                    boxes.append((w, ww, wh, bb[0], bb[1]))
                    tot_w += ww + word_pad_x * 2
                    max_h = max(max_h, wh)
                tot_w += gap * (len(words) - 1)

            px = (W - tot_w) // 2
            py = (382 if setup_txt else 362) - int((1.0 - enter_p) * 16)
            draw.rounded_rectangle(
                [(px - 20, py - 16), (px + tot_w + 20, py + max_h + 22)],
                radius=24,
                fill=(18, 14, 16, int(205 * vis)) if is_2d else (14, 14, 18, int(224 * vis)),
                outline=(border_rgb[0], border_rgb[1], border_rgb[2], int(135 * vis)),
                width=2,
            )
            cur_x = px
            for idx, (w, ww, wh, left_off, top_off) in enumerate(boxes):
                box_w = ww + word_pad_x * 2
                is_act = idx == active_idx
                if is_act:
                    draw.rounded_rectangle(
                        [(cur_x, py - 6), (cur_x + box_w, py + max_h + 12)],
                        radius=14,
                        fill=(252, 248, 244, int(250 * vis)),
                    )
                    draw.text((cur_x + word_pad_x - left_off, py - top_off + 2), w, font=pill_font, fill=(12, 10, 12, int(252 * vis)))
                else:
                    col = (224, 218, 214, int(230 * vis)) if idx < active_idx else (138, 134, 140, int(195 * vis))
                    draw.text((cur_x + word_pad_x - left_off, py - top_off + 2), w, font=pill_font, fill=col)
                cur_x += box_w + gap
        else:
            # Crimson Mirror / Echo Hero Impact Typography (@lokilevelup + @getkeyframes physics)
            imp_txt = beat["impact"]
            style = beat.get("style", "crimson_mirror")
            if t >= it - 0.09:
                dt = t - it
                imp_vis = arrive_ease(clamp((dt + 0.09) / 0.18, 0.0, 1.0)) * (1.0 - exit_p)
                sc = overshoot_scale(dt, 0.09, 0.22)
                ifnt = fonts["impact_lg"] if len(imp_txt) <= 10 else fonts["impact_md"]
                ibb = draw.textbbox((0, 0), imp_txt, font=ifnt)
                if (ibb[2] - ibb[0]) > 900:
                    ifnt = fonts["impact_sm"]
                    ibb = draw.textbbox((0, 0), imp_txt, font=ifnt)
                iw, ih = ibb[2] - ibb[0], ibb[3] - ibb[1]
                pad = 72
                tmp = Image.new("RGBA", (iw + pad * 2, ih + pad * 2), (0, 0, 0, 0))
                td = ImageDraw.Draw(tmp)
                col = (accent_rgb[0], accent_rgb[1], accent_rgb[2], int(252 * imp_vis)) if "crimson" in style else (252, 246, 240, int(252 * imp_vis))
                if is_2d:
                    td.text((pad, pad), imp_txt, font=ifnt, fill=col, stroke_width=4, stroke_fill=(24, 12, 18, int(228 * imp_vis)))
                else:
                    td.text((pad, pad), imp_txt, font=ifnt, fill=col)
                nw, nh = max(2, int(tmp.width * sc)), max(2, int(tmp.height * sc))
                scaled = tmp.resize((nw, nh), Image.Resampling.LANCZOS)
                ix = (W - nw) // 2
                iy = 368 - pad + int((1.0 - arrive_ease(clamp(dt / 0.18, 0.0, 1.0))) * 18)

                if "echo" in style and 0.0 <= dt <= 0.35:
                    ea = 0.28 * (1.0 - dt / 0.35) * imp_vis
                    echo = scaled.copy()
                    r, g, b, a = echo.split()
                    echo = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * ea))))
                    overlay.alpha_composite(echo, (ix, iy - 28))

                overlay.alpha_composite(scaled, (ix, iy))

                if style == "crimson_mirror":
                    ex_bb = td.textbbox((pad, pad), imp_txt, font=ifnt)
                    line_y = int(iy + ex_bb[3] * sc + 14)
                    draw.line([(W * 0.20, line_y), (W * 0.80, line_y)], fill=(border_rgb[0], border_rgb[1], border_rgb[2], int(115 * imp_vis)), width=2)
                    ref_c = tmp.crop((0, ex_bb[1], tmp.width, ex_bb[3])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    rw = max(2, int(ref_c.width * sc))
                    rh = max(2, int(ref_c.height * sc * 0.72))
                    arr = np.array(ref_c.resize((rw, rh), Image.Resampling.BILINEAR))
                    grad = np.linspace(0.32, 0.0, rh, dtype=np.float32)[:, None]
                    arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * grad * imp_vis).astype(np.uint8)
                    overlay.alpha_composite(Image.fromarray(arr, "RGBA"), ((W - rw) // 2, line_y + 4))
        # Clean lyric-only compositing (invisible Dopamine Loop pacing through 3D visuals & beat cuts — zero meta labels)
        break

    ov = np.array(overlay, dtype=np.float32)
    alpha = ov[:, :, 3:4] / 255.0
    out = base_rgb.astype(np.float32) * (1.0 - alpha) + ov[:, :, :3] * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


def produce_track(track_key: str, force: bool = False, style: str = "auto") -> Path | None:
    track = LYRIC_CATALOG[track_key]
    if not force:
        is_dup, reason = duplicate_guard.is_duplicate_song(track["song_title"], track["artist"])
        if is_dup:
            print(f"Skipping duplicate track {track['song_title']}: {reason}")
            return None

    mode = track.get("render_mode", "3d_dual") if style == "auto" else style
    is_2d = mode == "2d_aep"

    proj_dir = REPO_ROOT / "projects" / "series-dhh-lyric-videos" / track["slug"]
    audio_dir = proj_dir / "audio"
    out_dir = proj_dir / "output"
    work_dir = REPO_ROOT / "engine3d" / ".tmp" / track["slug"]
    audio_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Audio + SFX Weight
    raw_wav = audio_dir / "clip_raw.wav"
    master_wav = audio_dir / "master.wav"
    print(f"[1/5] Preparing weighted audio for {track['song_title']} ({mode})...")
    download_and_trim_audio(track["youtube_id"], track["start_sec"], track["duration"], raw_wav)
    build_weighted_audio(raw_wav, master_wav, track["sfx_cues"])

    # 2 & 3. Visual Pass (2D AEP Painted Cinema vs 3D Dual-Engine WebGL + Parallax)
    scene_list = track.get(
        "scenes",
        ["rooftop_golden_hour", "lakeside_twilight_boat", "fairylight_balcony"]
        if is_2d
        else ["sleepless_chair", "cracked_clock", "diverging_roads"],
    )
    p1_png, d1_png = work_dir / "s1.png", work_dir / "d1.png"
    p2_png, p3_png = work_dir / "s2.png", work_dir / "s3.png"
    par2_mp4, par3_mp4 = work_dir / "par_s2.mp4", work_dir / "par_s3.mp4"
    vfx1_mp4 = work_dir / "vfx_s1.mp4"

    if is_2d:
        print(f"[2/5] Loading/rendering 3 painterly 2D sunset scenes ({', '.join(scene_list)})...")
        graded_plates = []
        for s_idx, (p_out, s_name) in enumerate(zip((p1_png, p2_png, p3_png), scene_list), start=1):
            plate_rgb = load_or_render_2d_plate(proj_dir, p_out, s_name, s_idx)
            bgr = cv2.cvtColor(plate_rgb, cv2.COLOR_RGB2BGR)
            bgr = aep_cinema_engine.apply_deep_glow(bgr, threshold=185, bloom_factor=0.52)
            bgr = aep_cinema_engine.apply_cinema_grade(bgr, lift=8, contrast=1.08)
            graded_plates.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        s1_plate, s2_plate, s3_plate = graded_plates
        prism_flare_rgb = cv2.cvtColor(
            aep_cinema_engine.generate_rainbow_prism_flare(W, H, intensity=0.28, blur_radius=35),
            cv2.COLOR_BGR2RGB,
        )
        print("[3/5] 2D AEP Cinema optical stack ready (Deep Glow + Prism Flare + S-Curve)...")
    else:
        print(f"[2/5] Loading/rendering 3 distinct 3D scenes ({', '.join(scene_list)}) via Engine B...")
        load_or_render_3d_plate(proj_dir, p1_png, scene_list[0], 1)
        studio.extract_depth(p1_png, d1_png)

        load_or_render_3d_plate(proj_dir, p2_png, scene_list[1], 2)
        studio.render_parallax_clip(p2_png, par2_mp4, motion_type="orbit_dolly", duration=3.5, fps=track["fps"], bokeh_strength=0.30)

        load_or_render_3d_plate(proj_dir, p3_png, scene_list[2], 3)
        studio.render_parallax_clip(p3_png, par3_mp4, motion_type="dolly_in", duration=3.5, fps=track["fps"], bokeh_strength=0.35)

        print("[3/5] Running Engine A (Three.js WebGL 3D Stage + Depth Mesh Fusion on Scene 1)...")
        studio.render_vfx_scene({
            "bg": str(p1_png.relative_to(REPO_ROOT)),
            "depth": str(d1_png.relative_to(REPO_ROOT)),
            "depthScale": 1.65,
            "depthBias": -0.65,
            "bgEmissive": 0.62,
            "meshSegX": 84,
            "meshSegY": 150,
            "shadowMap": False,
            "bgColor": 0x040406,
            "fogColor": 0x060204,
            "fogDensity": 0.04,
            "cameraStart": [0, 1.45, 5.2],
            "lookAt": [0, 1.35, 0],
            "cameraMode": "orbit_dolly",
            "cameraStrength": 0.72,
            "particles": True,
            "particleCount": 140,
            "particleColor": 0xFF9C7A,
            "dopamineStage": {
                "accentColor": track.get("accent_hex", 0xE8222A),
                "spotPulse": True,
                "spotIntensity": 28.0,
                "orbPos": [0, 4.15, -1.2],
                "orbRadius": 0.28,
                "ringRadius": 0.44,
            },
            "duration": 2.5,
            "fps": track["fps"],
            "width": W,
            "height": H,
            "output": str(vfx1_mp4.relative_to(REPO_ROOT)),
        })
        s1_frames = read_clip_frames(vfx1_mp4)
        s2_frames = read_clip_frames(par2_mp4)
        s3_frames = read_clip_frames(par3_mp4)

    # 4. Composite Multi-Scene Cuts + Upper-Only Kinetic Lyrics + Optical Finish -> MP4
    print("[4/5] Compositing 3-scene cuts + upper-only lyrics -> MP4...")

    fonts = {
        "serif_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 50),
        "serif_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 64),
        "impact_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 78),
        "impact_md": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 98),
        "impact_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 132),
        "pill_word": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 60),
        "pill_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 48),
    }

    fps = int(track["fps"])
    dur = float(track["duration"])
    total_frames = int(round(dur * fps))
    beat_env = load_beat_envelope(master_wav, fps, total_frames)
    cut1_t = float(track["loop_steps"][2]["t"])
    cut2_t = float(track["loop_steps"][3]["t"])

    out_mp4 = out_dir / f"film_{track['slug']}.mp4"
    cover_jpg = out_dir / "cover.jpg"
    # Snap cover image cleanly onto a strong headline beat in Scene 2 or 3
    cover_beat = next((b for b in track["beats"] if b["mode"] in ("mirror", "echo")), track["beats"][0])
    cover_idx = min(total_frames - 1, int((float(cover_beat["impact_t"]) + 0.35) * fps))

    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    grain_rng = np.random.default_rng(2026)

    overlay_theme = "2d_amber" if is_2d else "3d_crimson"
    for idx in range(total_frames):
        t = idx / fps
        pulse = float(beat_env[idx])
        if is_2d:
            if t < cut1_t:
                base = sample_2d_ken_burns(s1_plate, t, cut1_t, 1)
            elif t < cut2_t:
                base = sample_2d_ken_burns(s2_plate, t - cut1_t, cut2_t - cut1_t, -1)
            else:
                base = sample_2d_ken_burns(s3_plate, t - cut2_t, dur - cut2_t, 1)
            base_f = base.astype(np.float32) * (1.0 + max(0.0, pulse - 0.35) * 0.08)
            base_f += prism_flare_rgb * (0.65 + 0.35 * math.sin(t * 0.9))
            comp = render_lyric_overlay(np.clip(base_f, 0, 255).astype(np.uint8), t, dur, track, fonts, theme=overlay_theme)
            fin = comp.astype(np.float32)
            if t < 0.30:
                fin *= arrive_ease(t / 0.30)
            elif t > dur - 0.45:
                fin *= (1.0 - leave_ease((t - (dur - 0.45)) / 0.45))
            noise = grain_rng.integers(-3, 4, size=(H, W, 1), dtype=np.int16)
            frame_u8 = np.clip(fin.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        else:
            if t < cut1_t:
                base = sample_pingpong(s1_frames, idx).copy()
            elif t < cut2_t:
                base = sample_pingpong(s2_frames, idx).copy()
            else:
                base = sample_pingpong(s3_frames, idx).copy()

            # Beat pulse subtle exposure lift
            if pulse > 0.35:
                base = np.clip(base.astype(np.float32) * (1.0 + 0.12 * (pulse - 0.35)), 0, 255).astype(np.uint8)

            comp = render_lyric_overlay(base, t, dur, track, fonts, theme=overlay_theme)

            # Half-res specular bloom
            small = cv2.resize(comp, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
            bright = np.maximum(0.0, small - 95.0) / 160.0
            bloom = cv2.resize(cv2.GaussianBlur(bright, (0, 0), sigmaX=9.0, sigmaY=9.0) * 88.0, (W, H), interpolation=cv2.INTER_LINEAR)
            fin = comp.astype(np.float32) + bloom

            if t < 0.30:
                fin *= arrive_ease(t / 0.30)
            elif t > dur - 0.45:
                fin *= (1.0 - leave_ease((t - (dur - 0.45)) / 0.45))

            noise = grain_rng.integers(-3, 4, size=(H, W, 1), dtype=np.int16)
            frame_u8 = np.clip(fin.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        if idx == cover_idx:
            Image.fromarray(frame_u8).save(cover_jpg, quality=94)
        proc.stdin.write(frame_u8.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with status {rc}")

    # Cleanup intermediate work_dir media
    for f in (p1_png, d1_png, p2_png, p3_png, par2_mp4, par3_mp4, vfx1_mp4):
        if f.exists():
            f.unlink()
    try:
        work_dir.rmdir()
    except OSError:
        pass

    # 5. Automated QA Gate & Queue Staging
    print("[5/5] Verifying render QA and staging queue entry...")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(out_mp4)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(probe.stdout)
    streams = {s["codec_type"]: s for s in info.get("streams", [])}
    v = streams.get("video", {})
    assert v.get("width") == W and v.get("height") == H and "audio" in streams, f"QA FAIL on {out_mp4}"
    actual_dur = float(info["format"]["duration"])
    assert abs(actual_dur - dur) <= 0.4, f"Duration mismatch: {actual_dur} vs {dur}"

    queue_dir = REPO_ROOT / "projects" / "queue"
    queue_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.datetime.now(IST).date().isoformat()
    existing_nums = [
        int(p.stem.split("_")[1])
        for p in queue_dir.glob(f"{today}_*.json")
        if len(p.stem.split("_")) > 1 and p.stem.split("_")[1].isdigit()
    ]
    existing_idx = max(existing_nums, default=0) + 1
    q_file = queue_dir / f"{today}_{existing_idx:02d}_{track['slug'].replace('-', '_')}.json"
    q_payload = {
        "title": track["title"],
        "slot_type": "ai_2d_lyric" if is_2d else "ai_3d_lyric",
        "render_style": mode,
        "song_title": track["song_title"],
        "artist": track["artist"],
        "video_path": str(out_mp4.relative_to(REPO_ROOT)),
        "cover_path": str(cover_jpg.relative_to(REPO_ROOT)),
        "duration": round(actual_dur, 2),
        "caption": track["caption"],
        "first_lyric": " ".join(track["beats"][0].get("words", [track["beats"][0].get("setup", "")])),
    }
    q_file.write_text(json.dumps(q_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"render PASS ({W}x{H}, dur={actual_dur:.2f}s) -> Queued: {q_file.name}")
    return q_file


def main():
    parser = argparse.ArgumentParser(description="Dual-Engine Dopamine Loop Lyric Reel Generator (Lyric Videos Only)")
    parser.add_argument("--song", choices=list(LYRIC_CATALOG.keys()), help="Specific catalog song key")
    parser.add_argument("--auto-daily", type=int, default=0, help="Generate up to N non-duplicate lyric reels")
    parser.add_argument("--top-up", type=int, default=0, help="Ensure projects/queue/ holds at least N lyric reels")
    parser.add_argument("--style", choices=["auto", "2d_aep", "3d_dual"], default="auto", help="Visual engine style (2d_aep old cinema vs 3d_dual)")
    parser.add_argument("--force", action="store_true", help="Allow regenerating even if song exists in duplicate registry")
    args = parser.parse_args()

    if args.song:
        produce_track(args.song, force=args.force, style=args.style)
        return

    queue_dir = REPO_ROOT / "projects" / "queue"
    queued_files = list(queue_dir.glob("*.json")) if queue_dir.exists() else []
    ai_queued_files = []
    for qf in queued_files:
        try:
            qd = json.loads(qf.read_text(encoding="utf-8"))
        except Exception:
            qd = {}
        if qd.get("slot_type", "ai_lyric") != "user_upload":
            ai_queued_files.append(qf)
    queued_slugs = " ".join(p.stem.lower() for p in ai_queued_files)

    if args.top_up > 0:
        needed = max(0, args.top_up - len(ai_queued_files))
        if needed == 0:
            print(f"AI queue already has {len(ai_queued_files)}/{args.top_up} lyric reels ready.")
            return
        target = needed
    else:
        target = max(1, args.auto_daily) if args.auto_daily > 0 else 1

    done = 0
    for key, trk in LYRIC_CATALOG.items():
        if done >= target:
            break
        if trk["slug"].replace("-", "_") in queued_slugs and not args.force:
            continue
        q = produce_track(key, force=args.force, style=args.style)
        if q:
            done += 1
    print(f"Batch complete: produced {done}/{target} Dual-Engine lyric reels.")


if __name__ == "__main__":
    main()
