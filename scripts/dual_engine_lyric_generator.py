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
import studio  # noqa: E402
import duplicate_guard  # noqa: E402


# ---------- Built-in Viral Lyric Catalog (DHH & Indie Only) ----------
LYRIC_CATALOG = {
    "cold_hours": {
        "slug": "cold-hours-aleemrk",
        "title": "Cold Hours — Aleemrk | Dual-3D Dopamine Loop Lyric Reel",
        "song_title": "Cold Hours",
        "artist": "Aleemrk • Prod. Umair",
        "youtube_id": "f-x83gtvqgA",
        "start_sec": 39.3,
        "duration": 29.8,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "plate_theme": "midnight_sleepless",
        "loop_steps": [
            {"t": 0.0, "flag": "STAKES", "label": "01 SLEEPLESS"},
            {"t": 3.0, "flag": "QUESTION", "label": "02 WAIT..."},
            {"t": 6.0, "flag": "TWIST ?", "label": "03 HEAD FAKE"},
            {"t": 15.0, "flag": "RE-HOOK", "label": "04 UNRESOLVED"},
        ],
        "sfx_cues": [
            {"t": 0.12, "type": "bulb_click", "gain_db": -16},
            {"t": 5.10, "type": "sub_swell", "dur": 0.9, "gain_db": -15},
            {"t": 6.00, "type": "kick_impact", "gain_db": -14},
            {"t": 15.00, "type": "tick_snap", "gain_db": -16},
            {"t": 22.80, "type": "kick_impact", "gain_db": -15},
        ],
        "beats": [
            {"id": "c1", "start": 0.0, "end": 3.0, "mode": "capsule", "setup": "Step 1 · Stakes", "words": ["Jaana", "teri", "yaadein", "sone", "nahi", "deti"], "impact_t": 0.3},
            {"id": "c2", "start": 3.0, "end": 6.0, "mode": "capsule", "setup": "Step 2 · Question", "words": ["Kab", "ho", "jaata", "hai", "savera..."], "impact_t": 3.4},
            {"id": "c3", "start": 6.0, "end": 9.0, "mode": "mirror", "setup": "Mujhe nahi pata", "impact": "MAT POOCHO NA", "impact_t": 6.2, "style": "crimson_mirror"},
            {"id": "c4", "start": 9.0, "end": 12.0, "mode": "capsule", "setup": "Khwaab poore karne ko", "words": ["sab", "kho", "dunga..."], "impact_t": 9.3},
            {"id": "c5", "start": 12.0, "end": 15.0, "mode": "mirror", "setup": "Pehle hi sab kho chuka hoon", "impact": "KYA KHAAK KHO DUNGA", "impact_t": 12.3, "style": "crimson_mirror"},
            {"id": "c6", "start": 15.0, "end": 19.2, "mode": "echo", "setup": "Akelepan mein lagta hai", "impact": "POORI RAAT RO DUNGA", "impact_t": 15.4, "style": "ivory_echo"},
            {"id": "c7", "start": 19.2, "end": 23.4, "mode": "capsule", "setup": "Asliyat se bhaag ke", "words": ["jaaunga", "kahan", "main", "bata", "de"], "impact_t": 19.6},
            {"id": "c8", "start": 23.4, "end": 27.6, "mode": "mirror", "setup": "Idhar kaafi pesh hote", "impact": "HAADSE", "impact_t": 25.0, "style": "crimson_mirror"},
            {"id": "c9", "start": 27.6, "end": 29.8, "mode": "echo", "setup": "Aleem... kidhar", "impact": "GHAYAB HO GAYE?", "impact_t": 27.9, "style": "crimson_echo"},
        ],
        "caption": "Pehle hi sab kho chuka hoon... ab kya khaak kho dunga. 🥀🕯️\n\nAleemrk — Cold Hours (Prod. Umair).\nBuilt with Dual-3D Engines (Three.js WebGL + Depth Anything V2 Parallax) & Dopamine Loop pacing.\n\nComment the next DHH song you want visualised 👇🔥\n\n#coldhours #aleemrk #desihiphop #dhh #3danimation #lyricvideo #kinetictypography #reelsindia #trendingreels",
    },
    "sajde": {
        "slug": "sajde-faheem-abdullah",
        "title": "Sajde — Faheem Abdullah | Dual-3D Dopamine Loop Lyric Reel",
        "song_title": "Sajde",
        "artist": "Faheem Abdullah & Huzaif Nazar",
        "youtube_id": "t9dUiCYJpiw",
        "start_sec": 56.0,
        "duration": 24.0,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "plate_theme": "courtyard_lantern",
        "loop_steps": [
            {"t": 0.0, "flag": "STAKES", "label": "01 SILENCE"},
            {"t": 4.0, "flag": "QUESTION", "label": "02 WHY WAIT?"},
            {"t": 10.0, "flag": "TWIST ?", "label": "03 THE DROP"},
            {"t": 18.0, "flag": "RE-HOOK", "label": "04 PRAYER"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 9.10, "type": "sub_swell", "dur": 0.9, "gain_db": -15},
            {"t": 10.00, "type": "kick_impact", "gain_db": -14},
            {"t": 18.00, "type": "tick_snap", "gain_db": -16},
        ],
        "beats": [
            {"id": "s1", "start": 0.0, "end": 5.0, "mode": "capsule", "setup": "Raaton ki khamoshi mein", "words": ["dil", "karta", "hai", "sajde"], "impact_t": 0.5},
            {"id": "s2", "start": 5.0, "end": 10.0, "mode": "capsule", "setup": "Tere naam ki", "words": ["har", "dua", "maangi", "maine"], "impact_t": 5.4},
            {"id": "s3", "start": 10.0, "end": 15.0, "mode": "mirror", "setup": "Aankhon mein chhupe", "impact": "SAJDE", "impact_t": 10.4, "style": "crimson_mirror"},
            {"id": "s4", "start": 15.0, "end": 20.0, "mode": "echo", "setup": "Bin bole samajh le", "impact": "KHAMOSHI", "impact_t": 15.4, "style": "ivory_echo"},
            {"id": "s5", "start": 20.0, "end": 24.0, "mode": "mirror", "setup": "Phir bhi tere liye", "impact": "SAJDE...", "impact_t": 20.4, "style": "crimson_mirror"},
        ],
        "caption": "Raaton ki khamoshi mein... har dua tere naam. 🕯️🥀✨\n\nFaheem Abdullah & Huzaif Nazar — Sajde.\nDual-3D WebGL + Depth Parallax lyric experience.\n\nWhich song next? Drop it below 👇\n\n#sajde #faheemabdullah #3dlyricvideo #hindisongs #aestheticreels #reelsindia #trendingreels",
    },
    "co2": {
        "slug": "co2-prateek-kuhad",
        "title": "Co2 — Prateek Kuhad | Dual-3D Dopamine Loop Lyric Reel",
        "song_title": "Co2",
        "artist": "Prateek Kuhad",
        "youtube_id": "U2SVMV0cE98",
        "start_sec": 34.0,
        "duration": 24.0,
        "fps": 30,
        "accent_hex": 0xE8222A,
        "plate_theme": "midnight_sleepless",
        "loop_steps": [
            {"t": 0.0, "flag": "STAKES", "label": "01 DISTANCE"},
            {"t": 4.5, "flag": "QUESTION", "label": "02 WHY NOW?"},
            {"t": 10.5, "flag": "TWIST ?", "label": "03 CONFESSION"},
            {"t": 18.0, "flag": "RE-HOOK", "label": "04 CLOSER"},
        ],
        "sfx_cues": [
            {"t": 0.15, "type": "bulb_click", "gain_db": -16},
            {"t": 9.60, "type": "sub_swell", "dur": 0.9, "gain_db": -16},
            {"t": 10.50, "type": "kick_impact", "gain_db": -15},
        ],
        "beats": [
            {"id": "p1", "start": 0.0, "end": 5.5, "mode": "capsule", "setup": "When I look", "words": ["into", "your", "eyes"], "impact_t": 0.5},
            {"id": "p2", "start": 5.5, "end": 10.5, "mode": "capsule", "setup": "Nothing else", "words": ["comes", "close", "to", "you"], "impact_t": 6.0},
            {"id": "p3", "start": 10.5, "end": 16.5, "mode": "mirror", "setup": "Maybe you were the", "impact": "ONLY ONE", "impact_t": 10.9, "style": "crimson_mirror"},
            {"id": "p4", "start": 16.5, "end": 24.0, "mode": "echo", "setup": "And I still", "impact": "BREATHE YOU IN", "impact_t": 17.0, "style": "ivory_echo"},
        ],
        "caption": "Nothing else comes close to you... 🌙🕯️\n\nPrateek Kuhad — Co2.\nDual-3D Depth Parallax + Dopamine Loop lyric visual.\n\n#co2 #prateekkuhad #indieindia #lyricvideo #3dcinema #reelsindia #aestheticreels",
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


# ---------- Symbolic Hero Plate Art for Engine B + Engine A Mesh ----------
def render_hero_plate(out_png: Path, theme: str = "midnight_sleepless"):
    """Generates high-contrast foreground/depth symbolic plate fed into Engine B Depth Anything V2."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # Pure obsidian backdrop + radial crimson chamber glow
    ctx.set_source_rgb(0.015, 0.008, 0.012)
    ctx.paint()
    rg = cairo.RadialGradient(W * 0.5, H * 0.62, 30, W * 0.5, H * 0.62, 720)
    rg.add_color_stop_rgba(0.0, 0.55, 0.08, 0.11, 0.92)
    rg.add_color_stop_rgba(0.45, 0.22, 0.03, 0.04, 0.55)
    rg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(rg)
    ctx.paint()

    # Window / arch architectural silhouette in midground
    ctx.set_source_rgba(0.06, 0.03, 0.04, 0.92)
    ctx.rectangle(W * 0.24, 700, W * 0.52, 740)
    ctx.fill()
    ctx.set_source_rgba(0.85, 0.16, 0.20, 0.45)
    ctx.set_line_width(3.0)
    ctx.rectangle(W * 0.24, 700, W * 0.52, 740)
    ctx.stroke()

    if theme == "courtyard_lantern":
        # Glowing suspended archway lantern
        lx, ly = W * 0.5, 980
        lg = cairo.RadialGradient(lx, ly, 8, lx, ly, 260)
        lg.add_color_stop_rgba(0.0, 1.0, 0.85, 0.65, 0.95)
        lg.add_color_stop_rgba(0.4, 0.90, 0.18, 0.16, 0.55)
        lg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.set_source(lg)
        ctx.arc(lx, ly, 260, 0, 2 * math.pi)
        ctx.fill()

    # Foreground seated crimson-rimmed figure on chair (clean depth plane separation)
    ctx.save()
    ctx.translate(W * 0.5, 1520)
    ctx.set_source_rgb(0.015, 0.008, 0.01)
    # Chair legs + frame
    ctx.rectangle(-135, -340, 18, 340)
    ctx.rectangle(-120, -165, 215, 18)
    ctx.rectangle(76, -155, 16, 155)
    ctx.fill()
    # Hunched figure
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

    # Bright red rim contour
    ctx.set_source_rgba(0.96, 0.18, 0.22, 0.95)
    ctx.set_line_width(4.5)
    ctx.arc(48, -376, 42.5, math.radians(-145), math.radians(15))
    ctx.stroke()
    ctx.move_to(-100, -178)
    ctx.curve_to(-104, -275, -52, -354, 18, -351)
    ctx.stroke()
    ctx.restore()

    surface.write_to_png(str(out_png))
    return out_png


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


def draw_dopamine_hud(overlay_draw: ImageDraw.ImageDraw, t: float, dur: float, loop_steps: list[dict], fonts: dict):
    """Renders @many.talks.biz bottom Dopamine Loop progress scrubber + active milestone flag."""
    y_bar = 1705
    x0, x1 = 105, W - 105
    bar_w = x1 - x0
    prog = clamp(t / max(0.1, dur), 0.0, 1.0)

    # Track line
    overlay_draw.line([(x0, y_bar), (x1, y_bar)], fill=(70, 72, 82, 190), width=4)
    cur_x = int(x0 + bar_w * prog)
    overlay_draw.line([(x0, y_bar), (cur_x, y_bar)], fill=(244, 240, 236, 245), width=5)

    # Tick marks for all milestones; only render badges for ACTIVE and NEXT UPCOMING (zero overlap!)
    active_step = loop_steps[0]
    next_step = None
    for idx, step in enumerate(loop_steps):
        if t >= float(step["t"]):
            active_step = step
            next_step = loop_steps[idx + 1] if idx + 1 < len(loop_steps) else None
        sx = int(x0 + bar_w * clamp(float(step["t"]) / dur, 0.0, 0.96))
        is_reached = t >= float(step["t"])
        tick_col = (248, 244, 240, 235) if is_reached else (110, 112, 124, 180)
        overlay_draw.line([(sx, y_bar - 16), (sx, y_bar + 4)], fill=tick_col, width=3)

    to_draw = [(active_step, False)]
    if next_step is not None:
        nx_active = int(x0 + bar_w * clamp(float(active_step["t"]) / dur, 0.0, 0.96))
        nx_next = int(x0 + bar_w * clamp(float(next_step["t"]) / dur, 0.0, 0.96))
        # Offset vertically if flags are very close on the timeline
        to_draw.append((next_step, abs(nx_next - nx_active) < 155))

    for idx_b, (step, stagger_up) in enumerate(to_draw):
        is_next = idx_b == 1
        sx = int(x0 + bar_w * clamp(float(step["t"]) / dur, 0.0, 0.96))
        flag_txt = step["flag"]
        bb = overlay_draw.textbbox((0, 0), flag_txt, font=fonts["hud_xs"])
        fw, fh = bb[2] - bb[0], bb[3] - bb[1]
        bx = clamp(sx - fw // 2 - 12, x0, x1 - fw - 24)
        by = (y_bar - fh - 74) if stagger_up else (y_bar - fh - 34)
        col = (242, 46, 52, 245) if is_next else (244, 240, 236, 235)
        bg_c = (210, 26, 34, 238) if is_next else (22, 22, 28, 230)
        overlay_draw.rounded_rectangle([(bx, by), (bx + fw + 24, by + fh + 14)], radius=8, fill=bg_c, outline=col, width=2)
        overlay_draw.text((bx + 12, by + 5), flag_txt, font=fonts["hud_xs"], fill=(252, 248, 244, 250))

    # Scrubber thumb glow circle
    overlay_draw.ellipse([(cur_x - 11, y_bar - 11), (cur_x + 11, y_bar + 11)], fill=(255, 252, 248, 255), outline=(235, 34, 42, 240), width=3)

    # Timecode & current Dopamine Loop step badge
    tc = f"{int(t // 60)}:{int(t % 60):02d} / {int(dur // 60)}:{int(dur % 60):02d}"
    overlay_draw.text((x0, y_bar + 22), tc, font=fonts["hud_sm"], fill=(195, 195, 205, 220))
    lbl = active_step["label"]
    lbb = overlay_draw.textbbox((0, 0), lbl, font=fonts["hud_sm"])
    overlay_draw.text((x1 - (lbb[2] - lbb[0]), y_bar + 22), lbl, font=fonts["hud_sm"], fill=(235, 78, 84, 235))


def render_lyric_overlay(base_rgb: np.ndarray, t: float, dur: float, track: dict, fonts: dict) -> np.ndarray:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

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
            draw.text(((W - sw) // 2, 275 + dy), setup_txt, font=sf, fill=(244, 236, 228, int(235 * vis)))

        if mode == "capsule":
            # Word-highlight capsule pill (@many.talks.biz style)
            words = beat["words"]
            elapsed = max(0.0, t - it)
            span = max(0.25, e - it - 0.15)
            active_idx = min(len(words) - 1, int((elapsed / span) * len(words)))
            gap = 20
            boxes = []
            tot_w = 0
            max_h = 0
            for w in words:
                bb = draw.textbbox((0, 0), w, font=fonts["pill_word"])
                ww, wh = bb[2] - bb[0], bb[3] - bb[1]
                boxes.append((w, ww, wh, bb[1]))
                tot_w += ww + 32
                max_h = max(max_h, wh)
            tot_w += gap * (len(words) - 1)
            px = (W - tot_w) // 2
            py = 1435
            draw.rounded_rectangle(
                [(px - 26, py - 20), (px + tot_w + 26, py + max_h + 26)],
                radius=28,
                fill=(14, 14, 18, int(218 * vis)),
                outline=(235, 38, 46, int(110 * vis)),
                width=2,
            )
            cur_x = px
            for idx, (w, ww, wh, top_off) in enumerate(boxes):
                is_act = idx == active_idx
                if is_act:
                    draw.rounded_rectangle(
                        [(cur_x - 10, py - 10), (cur_x + ww + 42, py + max_h + 16)],
                        radius=18,
                        fill=(252, 248, 244, int(248 * vis)),
                    )
                    draw.text((cur_x + 16, py - top_off + 2), w, font=fonts["pill_word"], fill=(12, 10, 12, int(252 * vis)))
                else:
                    col = (218, 212, 210, int(225 * vis)) if idx < active_idx else (130, 125, 132, int(190 * vis))
                    draw.text((cur_x + 16, py - top_off + 2), w, font=fonts["pill_word"], fill=col)
                cur_x += ww + 32 + gap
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
                iw, ih = ibb[2] - ibb[0], ibb[3] - ibb[1]
                pad = 72
                tmp = Image.new("RGBA", (iw + pad * 2, ih + pad * 2), (0, 0, 0, 0))
                td = ImageDraw.Draw(tmp)
                col = (242, 34, 42, int(252 * imp_vis)) if "crimson" in style else (252, 246, 240, int(252 * imp_vis))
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
                    draw.line([(W * 0.20, line_y), (W * 0.80, line_y)], fill=(235, 42, 48, int(115 * imp_vis)), width=2)
                    ref_c = tmp.crop((0, ex_bb[1], tmp.width, ex_bb[3])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    rw = max(2, int(ref_c.width * sc))
                    rh = max(2, int(ref_c.height * sc * 0.72))
                    arr = np.array(ref_c.resize((rw, rh), Image.Resampling.BILINEAR))
                    grad = np.linspace(0.32, 0.0, rh, dtype=np.float32)[:, None]
                    arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * grad * imp_vis).astype(np.uint8)
                    overlay.alpha_composite(Image.fromarray(arr, "RGBA"), ((W - rw) // 2, line_y + 4))
        break

    draw_dopamine_hud(draw, t, dur, track["loop_steps"], fonts)

    ov = np.array(overlay, dtype=np.float32)
    alpha = ov[:, :, 3:4] / 255.0
    out = base_rgb.astype(np.float32) * (1.0 - alpha) + ov[:, :, :3] * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


def produce_track(track_key: str, force: bool = False) -> Path | None:
    track = LYRIC_CATALOG[track_key]
    if not force:
        is_dup, reason = duplicate_guard.is_duplicate_song(track["song_title"], track["artist"])
        if is_dup:
            print(f"Skipping duplicate track {track['song_title']}: {reason}")
            return None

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
    print(f"[1/5] Preparing weighted audio for {track['song_title']}...")
    download_and_trim_audio(track["youtube_id"], track["start_sec"], track["duration"], raw_wav)
    build_weighted_audio(raw_wav, master_wav, track["sfx_cues"])

    # 2. Engine B: Hero Plate + Depth Anything V2 ONNX Z-Depth + Multi-Layer 3D Parallax
    print("[2/5] Running Engine B (Depth Anything V2 + Spatial Parallax)...")
    plate_png = work_dir / "hero_plate.png"
    depth_png = work_dir / "hero_depth.png"
    par_mp4 = work_dir / "parallax_pass.mp4"
    render_hero_plate(plate_png, track.get("plate_theme", "midnight_sleepless"))
    studio.extract_depth(plate_png, depth_png)
    studio.render_parallax_clip(
        plate_png,
        par_mp4,
        motion_type="orbit_dolly",
        duration=4.5,
        fps=track["fps"],
        bokeh_strength=0.35,
    )

    # 3. Engine A + Engine B Fusion: Three.js WebGL Dopamine Stage + Displaced 3D Depth Mesh
    print("[3/5] Running Engine A (Three.js WebGL 3D Stage + Depth Mesh Fusion)...")
    vfx_mp4 = work_dir / "vfx_pass.mp4"
    studio.render_vfx_scene({
        "bg": str(plate_png.relative_to(REPO_ROOT)),
        "depth": str(depth_png.relative_to(REPO_ROOT)),
        "depthScale": 1.65,
        "depthBias": -0.65,
        "bgEmissive": 0.58,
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
            "orbPos": [0, 3.48, -0.55],
            "orbRadius": 0.34,
            "ringRadius": 0.52,
        },
        "duration": 3.5,
        "fps": track["fps"],
        "width": W,
        "height": H,
        "output": str(vfx_mp4.relative_to(REPO_ROOT)),
    })

    # 4. Composite Dual-Engine 3D Passes + Dopamine Loop HUD + Kinetic Lyrics + Bloom + Grain
    print("[4/5] Compositing Dual-3D frames + Dopamine HUD + Kinetic Lyrics -> MP4...")
    vfx_frames = read_clip_frames(vfx_mp4)
    par_frames = read_clip_frames(par_mp4)

    fonts = {
        "serif_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 50),
        "serif_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/PlayfairDisplay-Italic.ttf"), 64),
        "impact_md": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 98),
        "impact_lg": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/Anton-Regular.ttf"), 132),
        "pill_word": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 66),
        "hud_sm": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 34),
        "hud_xs": ImageFont.truetype(str(REPO_ROOT / "assets/fonts/BebasNeue-Regular.ttf"), 28),
    }

    fps = int(track["fps"])
    dur = float(track["duration"])
    total_frames = int(round(dur * fps))
    beat_env = load_beat_envelope(master_wav, fps, total_frames)
    twist_t = float(track["loop_steps"][2]["t"])
    rehook_t = float(track["loop_steps"][3]["t"])

    out_mp4 = out_dir / f"film_{track['slug']}.mp4"
    cover_jpg = out_dir / "cover.jpg"
    cover_idx = min(total_frames - 1, int((twist_t + 0.5) * fps))

    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    grain_rng = np.random.default_rng(2026)

    for idx in range(total_frames):
        t = idx / fps
        pulse = float(beat_env[idx])
        vf = sample_pingpong(vfx_frames, idx)
        pf = sample_pingpong(par_frames, idx)

        # Crisp engine cut (no blurry ghost double-exposure):
        # Engine A+B WebGL Dopamine Stage drives Steps 1, 2 & 4; Engine B pure multi-layer parallax drives Step 3 Head Fake!
        if twist_t <= t < rehook_t:
            base = pf.copy()
        else:
            base = vf.copy()

        # Beat pulse subtle exposure lift
        if pulse > 0.35:
            base = np.clip(base.astype(np.float32) * (1.0 + 0.12 * (pulse - 0.35)), 0, 255).astype(np.uint8)

        comp = render_lyric_overlay(base, t, dur, track, fonts)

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
        raise RuntimeError(proc.stderr.read().decode("utf-8", errors="ignore"))

    # Cleanup intermediate work_dir media
    for f in (plate_png, depth_png, par_mp4, vfx_mp4):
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
    existing_idx = len(list(queue_dir.glob(f"{today}_*.json"))) + 1
    q_file = queue_dir / f"{today}_{existing_idx:02d}_{track['slug'].replace('-', '_')}.json"
    q_payload = {
        "title": track["title"],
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
    parser = argparse.ArgumentParser(description="Dual-Engine Dopamine Loop Lyric Reel Generator")
    parser.add_argument("--song", choices=list(LYRIC_CATALOG.keys()), help="Specific catalog song key")
    parser.add_argument("--auto-daily", type=int, default=0, help="Generate up to N non-duplicate lyric reels for daily queue")
    parser.add_argument("--force", action="store_true", help="Allow regenerating even if song exists in duplicate registry")
    args = parser.parse_args()

    if args.song:
        produce_track(args.song, force=args.force)
        return

    target = max(1, args.auto_daily) if args.auto_daily > 0 else 1
    done = 0
    for key in LYRIC_CATALOG:
        if done >= target:
            break
        q = produce_track(key, force=args.force)
        if q:
            done += 1
    print(f"Batch complete: produced {done}/{target} Dual-Engine Dopamine-Loop lyric reels.")


if __name__ == "__main__":
    main()
