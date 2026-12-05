#!/usr/bin/env python3
"""
Downers at Dusk — Moody DHH Lyric Reel Renderer (@getkeyframes + @lokilevelup rules)
- Pure obsidian void + single warm-crimson spotlight + red rim-lit silhouettes/props
- Real Disney cubic-bezier easing, anticipation pullback, pendulum & echo follow-through
- Dual-contrast editorial typography (Playfair Display Italic + Anton/Bebas Condensed)
- Streams raw RGB24 frames directly to ffmpeg (zero frame PNG bloat on disk)
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
W, H = 1080, 1920


# ---------- Easing & Physics (@getkeyframes Lesson 1: Illusion of Life) ----------
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def cubic_bezier_ease(t: float, p1x: float, p1y: float, p2x: float, p2y: float) -> float:
    t = clamp(t, 0.0, 1.0)
    # Solve x(u) = t via 6 Newton-Raphson iterations
    u = t
    for _ in range(6):
        inv = 1.0 - u
        x = 3.0 * inv * inv * u * p1x + 3.0 * inv * u * u * p2x + u * u * u
        dx = 3.0 * inv * inv * p1x + 6.0 * inv * u * (p2x - p1x) + 3.0 * u * u * (1.0 - p2x)
        if abs(dx) < 1e-6:
            break
        u = clamp(u - (x - t) / dx, 0.0, 1.0)
    inv = 1.0 - u
    return 3.0 * inv * inv * u * p1y + 3.0 * inv * u * u * p2y + u * u * u


def arrive_ease(t: float) -> float:
    return cubic_bezier_ease(t, 0.16, 1.0, 0.30, 1.0)


def leave_ease(t: float) -> float:
    return cubic_bezier_ease(t, 0.70, 0.0, 0.84, 0.0)


def overshoot_scale(dt: float, ant_dur: float = 0.09, snap_dur: float = 0.24) -> float:
    """Pull back cleanly (-7%) during anticipation window before snapping past 1.04 -> 1.00."""
    if dt < 0.0:
        # anticipation phase before dt == 0
        p = clamp(1.0 + dt / ant_dur, 0.0, 1.0)
        return 1.0 - 0.07 * math.sin(p * math.pi * 0.5)
    p = clamp(dt / snap_dur, 0.0, 1.0)
    if p < 0.55:
        return 0.93 + 0.12 * arrive_ease(p / 0.55)
    return 1.05 - 0.05 * arrive_ease((p - 0.55) / 0.45)


# ---------- Audio Reactivity Helper ----------
def load_beat_envelope(wav_path: Path, fps: int, total_frames: int) -> np.ndarray:
    import wave
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    env = np.zeros(total_frames, dtype=np.float32)
    win = max(1, int(sr / fps))
    for i in range(total_frames):
        s = i * win
        e = min(len(data), s + win)
        if e > s:
            env[i] = float(np.sqrt(np.mean(data[s:e] ** 2)))
    mx = max(1e-4, float(np.max(env)))
    env = np.clip(env / mx, 0.0, 1.0)
    # Smooth decay so kicks pulse brightly and settle gracefully
    smoothed = np.copy(env)
    for i in range(1, total_frames):
        smoothed[i] = max(env[i], smoothed[i - 1] * 0.78)
    return smoothed


# ---------- Dust Particle System ----------
def init_dust(count: int = 65):
    rng = np.random.default_rng(42)
    return {
        "x": rng.uniform(0.18 * W, 0.82 * W, count),
        "y": rng.uniform(0.12 * H, 0.90 * H, count),
        "r": rng.uniform(1.4, 4.2, count),
        "vx": rng.uniform(-7.0, 7.0, count),
        "vy": rng.uniform(-22.0, -7.0, count),
        "phase": rng.uniform(0, 2 * math.pi, count),
    }


# ---------- Vector Scene Helpers (PyCairo) ----------
def draw_volumetric_lamp_and_dust(ctx, t: float, swing_deg: float, light_gain: float, dust: dict, bulb_y: float = 590.0):
    cx = W * 0.5
    rad = math.radians(swing_deg)
    bulb_x = cx + math.sin(rad) * bulb_y
    by = math.cos(rad) * bulb_y

    # Flicker on right around bulb_click at 0.15s
    if t < 0.15:
        on = 0.08
    elif t < 0.42:
        on = 0.35 + 0.65 * arrive_ease((t - 0.15) / 0.27) * (0.7 + 0.3 * math.sin(t * 95))
    else:
        on = 1.0
    power = light_gain * on

    # Soft crimson spotlight cone radiating downward from bulb
    cone_top_w = 24.0
    cone_bot_w = 780.0
    cone_h = 1280.0
    lag_rad = math.radians(swing_deg * 1.18)  # subtle secondary follow-through on light beam
    end_x = bulb_x + math.sin(lag_rad) * cone_h
    end_y = by + math.cos(lag_rad) * cone_h

    pat = cairo.LinearGradient(bulb_x, by, end_x, end_y)
    pat.add_color_stop_rgba(0.0, 1.00, 0.66, 0.48, 0.38 * power)
    pat.add_color_stop_rgba(0.20, 0.82, 0.14, 0.14, 0.26 * power)
    pat.add_color_stop_rgba(0.75, 0.52, 0.05, 0.08, 0.10 * power)
    pat.add_color_stop_rgba(1.0, 0.20, 0.01, 0.02, 0.0)

    ctx.save()
    ctx.move_to(bulb_x - cone_top_w, by)
    ctx.line_to(bulb_x + cone_top_w, by)
    ctx.line_to(end_x + cone_bot_w * 0.5, end_y)
    ctx.line_to(end_x - cone_bot_w * 0.5, end_y)
    ctx.close_path()
    ctx.set_source(pat)
    ctx.fill()
    ctx.restore()

    # Hanging wire (cubic curve lag)
    ctx.save()
    ctx.set_source_rgba(0.65, 0.56, 0.54, 0.72 * min(1.0, power + 0.25))
    ctx.set_line_width(2.4)
    ctrl_x = cx + math.sin(rad * 0.55) * (bulb_y * 0.48)
    ctx.move_to(cx, -10)
    ctx.curve_to(cx, by * 0.32, ctrl_x, by * 0.68, bulb_x, by - 16)
    ctx.stroke()

    # Bulb socket cap
    ctx.set_source_rgba(0.18, 0.12, 0.12, 0.95)
    ctx.arc(bulb_x, by - 14, 11, 0, 2 * math.pi)
    ctx.fill()

    # Radial halo around bulb
    halo = cairo.RadialGradient(bulb_x, by, 4, bulb_x, by, 175)
    halo.add_color_stop_rgba(0.0, 1.0, 0.92, 0.82, 0.95 * power)
    halo.add_color_stop_rgba(0.18, 0.98, 0.45, 0.32, 0.55 * power)
    halo.add_color_stop_rgba(0.55, 0.72, 0.08, 0.10, 0.18 * power)
    halo.add_color_stop_rgba(1.0, 0.30, 0.0, 0.02, 0.0)
    ctx.set_source(halo)
    ctx.arc(bulb_x, by, 175, 0, 2 * math.pi)
    ctx.fill()

    # Crisp glass bulb core
    ctx.set_source_rgba(1.0, 0.95, 0.88, min(1.0, 0.96 * power + 0.15))
    ctx.arc(bulb_x, by + 3, 18, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()

    # Lit dust motes strictly inside or near the beam cone
    for i in range(len(dust["x"])):
        dx = (dust["x"][i] + dust["vx"][i] * t) % W
        dy = (dust["y"][i] + dust["vy"][i] * t) % H
        twinkle = 0.5 + 0.5 * math.sin(t * 2.4 + dust["phase"][i])
        # Distance from cone centerline
        cone_cx = bulb_x + (dy - by) * math.sin(lag_rad) * 0.4 if dy > by else cx
        cone_half = 90.0 + max(0.0, dy - by) * 0.38
        cone_factor = clamp(1.0 - abs(dx - cone_cx) / cone_half, 0.0, 1.0)
        alpha = cone_factor * twinkle * 0.65 * power
        if alpha > 0.03:
            ctx.set_source_rgba(1.0, 0.72, 0.62, alpha)
            ctx.arc(dx, dy, dust["r"][i], 0, 2 * math.pi)
            ctx.fill()


def draw_crimson_sonar_rings(ctx, cx: float, cy: float, t: float, beat_pulse: float, alpha_scale: float = 1.0):
    ctx.save()
    for ring_idx in range(6):
        base_r = 120.0 + ring_idx * 90.0 + ((t * 42.0) % 90.0)
        fade = clamp(1.0 - (base_r - 120.0) / 560.0, 0.0, 1.0) * (0.28 + 0.42 * beat_pulse) * alpha_scale
        ctx.set_source_rgba(0.88, 0.10, 0.14, fade)
        ctx.set_line_width(2.2)
        ctx.set_dash([14.0, 18.0], ring_idx * 9.0)
        ctx.arc(cx, cy, base_r, 0, 2 * math.pi)
        ctx.stroke()
    ctx.restore()


def draw_slumped_chair_silhouette(ctx, cx: float, floor_y: float, beat_pulse: float, breath: float, alpha: float = 1.0):
    """Draws the iconic @lokilevelup silhouette on a minimalist chair with crisp crimson rim light."""
    ctx.save()
    ctx.translate(cx, floor_y)
    # Subtle floor contact shadow glow
    sh = cairo.RadialGradient(0, 0, 10, 0, 0, 270)
    sh.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.85 * alpha)
    sh.add_color_stop_rgba(0.6, 0.25, 0.02, 0.03, 0.25 * alpha)
    sh.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.save()
    ctx.scale(1.0, 0.18)
    ctx.set_source(sh)
    ctx.arc(0, 0, 270, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()

    # Subtle breathing & beat-kick settle
    bob = -4.0 * breath - 6.0 * beat_pulse

    # Chair geometry (profile facing right, dark silhouette)
    ctx.set_source_rgba(0.02, 0.01, 0.01, alpha)
    # Backrest post (left side)
    ctx.move_to(-142, -370)
    ctx.line_to(-126, -370)
    ctx.line_to(-112, 0)
    ctx.line_to(-128, 0)
    ctx.close_path()
    ctx.fill()
    # Seat & front leg
    ctx.rectangle(-124, -172, 224, 18)
    ctx.fill()
    ctx.rectangle(76, -162, 16, 162)
    ctx.fill()

    # Slumped body silhouette
    ctx.move_to(-108, -172)
    ctx.curve_to(-114, -275 + bob, -62, -368 + bob, 14, -365 + bob)
    ctx.curve_to(68, -362 + bob, 98, -280 + bob, 96, -182)
    ctx.line_to(116, -162)  # knees
    ctx.line_to(122, 0)     # front shin/foot
    ctx.line_to(90, 0)
    ctx.line_to(82, -140)
    ctx.line_to(-108, -158)
    ctx.close_path()
    ctx.fill()

    # Hunched head + neck
    hx = 48.0
    hy = -388.0 + bob * 1.15
    ctx.arc(hx, hy, 44, 0, 2 * math.pi)
    ctx.fill()

    # Crisp crimson rim-light along head & upper spine (brightest light source hits top-back edge)
    rim_alpha = (0.78 + 0.22 * beat_pulse) * alpha
    for lw, a in [(9.0, 0.22 * rim_alpha), (3.5, 0.95 * rim_alpha)]:
        ctx.set_source_rgba(0.95, 0.14, 0.18, a)
        ctx.set_line_width(lw)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        # Head top/back rim arc
        ctx.new_sub_path()
        ctx.arc(hx, hy, 44.5, math.radians(-135), math.radians(15))
        ctx.stroke()
        # Curved back spine rim arc
        ctx.new_sub_path()
        ctx.move_to(-104, -188)
        ctx.curve_to(-108, -282 + bob, -55, -366 + bob, 14, -364 + bob)
        ctx.stroke()

    ctx.restore()


def draw_diverging_roads_scene(ctx, cx: float, horizon_y: float, progress: float, beat_pulse: float):
    """Scene 3: Two luminous crimson-rimmed paths diverging into darkness from one central fork."""
    ctx.save()
    fade = clamp(progress * 4.5, 0.0, 1.0)
    # Soft central horizon glow
    hg = cairo.RadialGradient(cx, horizon_y, 8, cx, horizon_y, 380)
    hg.add_color_stop_rgba(0.0, 0.96, 0.22, 0.22, 0.45 * fade)
    hg.add_color_stop_rgba(0.5, 0.52, 0.04, 0.06, 0.18 * fade)
    hg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(hg)
    ctx.arc(cx, horizon_y, 380, 0, 2 * math.pi)
    ctx.fill()

    # Two sweeping perspective ribbon paths splitting left and right downward
    for sign in (-1.0, 1.0):
        # Inner road fill
        ctx.move_to(cx, horizon_y + 10)
        ctx.curve_to(cx + sign * 80, horizon_y + 240, cx + sign * 240, horizon_y + 540, cx + sign * 480, H + 40)
        ctx.line_to(cx + sign * 220, H + 40)
        ctx.curve_to(cx + sign * 110, horizon_y + 520, cx + sign * 30, horizon_y + 240, cx, horizon_y + 10)
        ctx.close_path()
        rg = cairo.LinearGradient(cx, horizon_y, cx + sign * 350, H)
        rg.add_color_stop_rgba(0.0, 0.75, 0.08, 0.12, 0.35 * fade)
        rg.add_color_stop_rgba(1.0, 0.12, 0.01, 0.02, 0.06 * fade)
        ctx.set_source(rg)
        ctx.fill()

        # Glowing outer curb line
        ctx.set_source_rgba(0.95, 0.20, 0.24, (0.72 + 0.25 * beat_pulse) * fade)
        ctx.set_line_width(3.2)
        ctx.move_to(cx, horizon_y + 10)
        ctx.curve_to(cx + sign * 80, horizon_y + 240, cx + sign * 240, horizon_y + 540, cx + sign * 480, H + 40)
        ctx.stroke()

    # Sleek human coat silhouette standing at the fork facing the diverging paths
    fx, fy = cx, horizon_y + 135
    ctx.set_source_rgba(0.02, 0.01, 0.01, fade)
    ctx.arc(fx, fy - 76, 15, 0, 2 * math.pi)
    ctx.fill()
    ctx.move_to(fx - 22, fy - 54)
    ctx.curve_to(fx - 26, fy - 24, fx - 20, fy + 6, fx - 14, fy + 26)
    ctx.line_to(fx - 4, fy + 26)
    ctx.line_to(fx - 2, fy - 4)
    ctx.line_to(fx + 2, fy - 4)
    ctx.line_to(fx + 4, fy + 26)
    ctx.line_to(fx + 14, fy + 26)
    ctx.curve_to(fx + 20, fy + 6, fx + 26, fy - 24, fx + 22, fy - 54)
    ctx.curve_to(fx + 10, fy - 58, fx - 10, fy - 58, fx - 22, fy - 54)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgba(0.96, 0.24, 0.28, 0.9 * fade)
    ctx.set_line_width(2.4)
    ctx.arc(fx, fy - 76, 15.5, math.radians(-165), math.radians(-15))
    ctx.stroke()
    ctx.move_to(fx - 21, fy - 54)
    ctx.curve_to(fx - 10, fy - 59, fx + 10, fy - 59, fx + 21, fy - 54)
    ctx.stroke()
    ctx.restore()


def draw_fate_palm_scene(ctx, cx: float, cy: float, progress: float, beat_pulse: float):
    """Scene 4: Organic curved open palm silhouette with glowing destiny lines dissolving into embers."""
    ctx.save()
    fade = clamp(progress * 5.0, 0.0, 1.0)
    dissolve = clamp((progress - 0.55) / 0.42, 0.0, 1.0)  # fractures right around "HAATH SE"

    # Palm halo
    pg = cairo.RadialGradient(cx, cy, 18, cx, cy, 340)
    pg.add_color_stop_rgba(0.0, 0.85, 0.14, 0.16, 0.36 * fade)
    pg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(pg)
    ctx.arc(cx, cy, 340, 0, 2 * math.pi)
    ctx.fill()

    # Smooth anatomical palm + rounded curved fingers
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(cx - 64, cy + 265)
    ctx.curve_to(cx - 72, cy + 170, cx - 96, cy + 108, cx - 102, cy + 62)
    # Thumb
    ctx.curve_to(cx - 148, cy + 38, cx - 188, cy + 4, cx - 178, cy - 16)
    ctx.curve_to(cx - 168, cy - 36, cx - 134, cy - 18, cx - 96, cy + 10)
    # Index finger
    ctx.curve_to(cx - 98, cy - 75, cx - 96, cy - 172, cx - 82, cy - 196)
    ctx.curve_to(cx - 66, cy - 208, cx - 50, cy - 196, cx - 48, cy - 42)
    # Middle finger
    ctx.curve_to(cx - 38, cy - 125, cx - 30, cy - 224, cx - 8, cy - 238)
    ctx.curve_to(cx + 12, cy - 246, cx + 26, cy - 228, cx + 26, cy - 36)
    # Ring finger
    ctx.curve_to(cx + 40, cy - 115, cx + 52, cy - 200, cx + 70, cy - 208)
    ctx.curve_to(cx + 88, cy - 210, cx + 96, cy - 190, cx + 82, cy - 18)
    # Pinky finger
    ctx.curve_to(cx + 102, cy - 82, cx + 116, cy - 138, cx + 132, cy - 142)
    ctx.curve_to(cx + 150, cy - 142, cx + 154, cy - 114, cx + 102, cy + 68)
    # Outer palm + wrist
    ctx.curve_to(cx + 96, cy + 125, cx + 76, cy + 185, cx + 68, cy + 265)
    ctx.close_path()

    ctx.set_source_rgba(0.03, 0.01, 0.01, 0.96 * fade)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.92, 0.16, 0.20, (0.82 + 0.18 * beat_pulse) * fade)
    ctx.set_line_width(3.2)
    ctx.stroke()

    # Glowing palm/fate lines breaking into embers
    line_alpha = (1.0 - dissolve * 0.88) * fade
    ctx.set_source_rgba(1.0, 0.78, 0.65, line_alpha)
    ctx.set_line_width(3.2)
    ctx.move_to(cx - 64, cy + 10)
    ctx.curve_to(cx - 10, cy + 32, cx + 45, cy + 12, cx + 82, cy - 8)
    ctx.stroke()
    ctx.move_to(cx - 50, cy + 68)
    ctx.curve_to(cx - 12, cy + 48, cx + 12, cy + 95, cx + 38, cy + 148)
    ctx.stroke()

    # Rising glowing embers when palm lines wipe away
    if dissolve > 0.02:
        rng = np.random.default_rng(19)
        for _ in range(36):
            ex = cx + rng.uniform(-110, 110) + math.sin(dissolve * 6 + _) * 18
            ey = cy + 60 + rng.uniform(-80, 60) - dissolve * rng.uniform(120, 420)
            ea = clamp(1.0 - dissolve * 0.7, 0.0, 1.0) * fade
            ctx.set_source_rgba(1.0, rng.uniform(0.25, 0.65), 0.18, ea)
            ctx.arc(ex, ey, rng.uniform(2.0, 5.5), 0, 2 * math.pi)
            ctx.fill()
    ctx.restore()


def draw_cracked_roman_clock(ctx, cx: float, cy: float, t: float, progress: float, beat_pulse: float):
    """Scene 5: @lokilevelup homage — glowing warm cream Roman-numeral clock with hairline cracks & moving red hands."""
    ctx.save()
    r = 258.0
    fade = clamp(progress * 5.0, 0.0, 1.0)

    # Outer crimson corona bloom
    corona = cairo.RadialGradient(cx, cy, r * 0.75, cx, cy, r * 1.48)
    corona.add_color_stop_rgba(0.0, 0.90, 0.14, 0.16, 0.55 * fade)
    corona.add_color_stop_rgba(0.65, 0.45, 0.03, 0.04, 0.18 * fade)
    corona.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(corona)
    ctx.arc(cx, cy, r * 1.48, 0, 2 * math.pi)
    ctx.fill()

    # Warm lit clock face
    face = cairo.RadialGradient(cx - 10, cy + 18, 12, cx, cy, r)
    face.add_color_stop_rgba(0.0, 1.00, 0.96, 0.90, 0.98 * fade)
    face.add_color_stop_rgba(0.65, 0.92, 0.80, 0.74, 0.96 * fade)
    face.add_color_stop_rgba(1.0, 0.55, 0.24, 0.22, 0.96 * fade)
    ctx.set_source(face)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.fill()

    # Crimson rim bezel
    ctx.set_source_rgba(0.75, 0.12, 0.14, fade)
    ctx.set_line_width(9.0)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.stroke()

    # 60 ticks
    for idx in range(60):
        ang = math.radians(idx * 6.0 - 90.0)
        is_hr = (idx % 5 == 0)
        r0 = r - (24 if is_hr else 14)
        r1 = r - 7
        ctx.set_source_rgba(0.28, 0.06, 0.06, 0.88 * fade)
        ctx.set_line_width(4.0 if is_hr else 1.8)
        ctx.move_to(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
        ctx.line_to(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
        ctx.stroke()

    # Roman numerals
    romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    ctx.select_font_face("Liberation Serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(29)
    for idx, label in enumerate(romans):
        ang = math.radians(idx * 30.0 - 90.0)
        tx = cx + math.cos(ang) * (r - 58)
        ty = cy + math.sin(ang) * (r - 58)
        ext = ctx.text_extents(label)
        ctx.set_source_rgba(0.40, 0.08, 0.08, 0.92 * fade)
        ctx.move_to(tx - ext.width * 0.5 - ext.x_bearing, ty + ext.height * 0.5)
        ctx.show_text(label)

    # Glass hairline fractures
    ctx.set_source_rgba(1.0, 0.98, 0.96, 0.55 * fade)
    ctx.set_line_width(1.6)
    ctx.move_to(cx + 15, cy - 220)
    ctx.line_to(cx - 8, cy + 4)
    ctx.line_to(cx + 140, cy + 110)
    ctx.move_to(cx - 8, cy + 4)
    ctx.line_to(cx - 125, cy + 165)
    ctx.stroke()

    # Animated eased clock hands (minute & ticking second hand)
    sec_step = math.floor(t * 2.0) + arrive_ease((t * 2.0) % 1.0)
    sec_ang = math.radians(sec_step * 18.0 - 90.0)
    min_ang = math.radians(102.0 + t * 8.0 - 90.0)
    hr_ang = math.radians(338.0 - 90.0)

    for ang, length, lw in [(hr_ang, 128, 11.0), (min_ang, 182, 7.5)]:
        ctx.set_source_rgba(0.58, 0.06, 0.08, fade)
        ctx.set_line_width(lw)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx, cy)
        ctx.line_to(cx + math.cos(ang) * length, cy + math.sin(ang) * length)
        ctx.stroke()

    ctx.set_source_rgba(0.92, 0.14, 0.18, fade)
    ctx.set_line_width(3.0)
    ctx.move_to(cx - math.cos(sec_ang) * 32, cy - math.sin(sec_ang) * 32)
    ctx.line_to(cx + math.cos(sec_ang) * 210, cy + math.sin(sec_ang) * 210)
    ctx.stroke()
    ctx.arc(cx, cy, 11, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def draw_skyline_farewell_scene(ctx, cx: float, floor_y: float, progress: float, beat_pulse: float):
    """Scene 6: Distant glowing minimal window pins + lone rim-lit silhouette stretching shadow."""
    ctx.save()
    fade = clamp(progress * 4.5, 0.0, 1.0) * (1.0 - clamp((progress - 0.85) / 0.15, 0.0, 1.0))

    # Distant muted dark skyline blocks + tiny warm/crimson lit dots
    rng = np.random.default_rng(77)
    x = 60
    while x < W - 60:
        bw = int(rng.integers(58, 125))
        bh = int(rng.integers(140, 390))
        ctx.set_source_rgba(0.03, 0.015, 0.02, 0.85 * fade)
        ctx.rectangle(x, floor_y - bh, bw - 8, bh)
        ctx.fill()
        # Sparse window pinpoints
        for _ in range(int(rng.integers(2, 6))):
            wx = x + int(rng.integers(12, max(16, bw - 22)))
            wy = floor_y - int(rng.integers(24, bh - 18))
            ctx.set_source_rgba(0.95, 0.42, 0.36, rng.uniform(0.25, 0.65) * fade)
            ctx.rectangle(wx, wy, 6, 8)
            ctx.fill()
        x += bw

    # Lone standing silhouette at center-right
    sx = cx
    sy = floor_y + 120
    # Stretched red floor glow shadow
    sh = cairo.LinearGradient(sx, sy, sx, sy + 280)
    sh.add_color_stop_rgba(0.0, 0.88, 0.12, 0.16, 0.38 * fade)
    sh.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(sh)
    ctx.move_to(sx - 24, sy)
    ctx.line_to(sx + 24, sy)
    ctx.line_to(sx + 74, sy + 280)
    ctx.line_to(sx - 74, sy + 280)
    ctx.close_path()
    ctx.fill()

    ctx.set_source_rgba(0.02, 0.01, 0.01, fade)
    ctx.arc(sx, sy - 236, 28, 0, 2 * math.pi)
    ctx.fill()
    ctx.move_to(sx - 44, sy - 198)
    ctx.curve_to(sx - 50, sy - 135, sx - 42, sy - 68, sx - 28, sy)
    ctx.line_to(sx - 8, sy)
    ctx.line_to(sx - 4, sy - 68)
    ctx.line_to(sx + 4, sy - 68)
    ctx.line_to(sx + 8, sy)
    ctx.line_to(sx + 28, sy)
    ctx.curve_to(sx + 42, sy - 68, sx + 50, sy - 135, sx + 44, sy - 198)
    ctx.curve_to(sx + 22, sy - 208, sx - 22, sy - 208, sx - 44, sy - 198)
    ctx.close_path()
    ctx.fill()

    # Top head & curved shoulder coat rim contour
    ctx.set_source_rgba(0.96, 0.18, 0.22, (0.82 + 0.18 * beat_pulse) * fade)
    ctx.set_line_width(3.0)
    ctx.arc(sx, sy - 236, 28.5, math.radians(-165), math.radians(-15))
    ctx.stroke()
    ctx.move_to(sx - 44, sy - 198)
    ctx.curve_to(sx - 22, sy - 209, sx + 22, sy - 209, sx + 44, sy - 198)
    ctx.stroke()
    ctx.restore()


# ---------- Dual-Contrast Editorial Typography Engine ----------
def load_fonts(spec: dict) -> dict:
    typo = spec["typography"]
    return {
        "serif_sm": ImageFont.truetype(str(BASE_DIR / typo["serif_italic"]), 54),
        "serif_lg": ImageFont.truetype(str(BASE_DIR / typo["serif_italic"]), 66),
        "impact_md": ImageFont.truetype(str(BASE_DIR / typo["anton"] if "anton" in typo else BASE_DIR / typo["heavy_caps"]), 118),
        "impact_lg": ImageFont.truetype(str(BASE_DIR / typo["heavy_caps"]), 146),
        "condensed": ImageFont.truetype(str(BASE_DIR / typo["impact_caps"]), 96),
    }


def measure_text(draw: ImageDraw.ImageDraw, text: str, font) -> tuple[int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1]


def render_beat_typography(base_rgb: np.ndarray, t: float, beat: dict, fonts: dict, ant_sec: float) -> np.ndarray:
    s, e, it = beat["start"], beat["end"], beat["impact_t"]
    if t < s or t > e:
        return base_rgb

    # Entrance & exit curves
    enter_p = arrive_ease(clamp((t - s) / 0.28, 0.0, 1.0))
    exit_p = leave_ease(clamp((t - (e - 0.18)) / 0.18, 0.0, 1.0))
    vis = enter_p * (1.0 - exit_p)
    if vis <= 0.01:
        return base_rgb

    layout = beat["layout"]
    if layout == "top_whisper":
        setup_y, impact_y = 285, 368
    elif layout == "center_bridge":
        setup_y, impact_y = 355, 442
    elif layout == "bottom_clock":
        setup_y, impact_y = 290, 382
    else:  # upper_spotlight
        setup_y, impact_y = 282, 372

    setup_txt = beat.get("setup", "")
    impact_txt = beat.get("impact", "")
    sub_tail = beat.get("sub_tail", "")
    style = beat.get("style", "crimson_mirror")

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1) Serif Italic Setup Line
    if setup_txt:
        sf = fonts["serif_lg"] if len(setup_txt) < 18 else fonts["serif_sm"]
        sw, sh = measure_text(draw, setup_txt, sf)
        dy_setup = int((1.0 - enter_p) * 26)
        sx = (W - sw) // 2
        sy = setup_y + dy_setup
        draw.text((sx, sy), setup_txt, font=sf, fill=(244, 236, 228, int(235 * vis)))

    # 2) Impact Word with Anticipation + Overshoot + Echo/Mirror
    if impact_txt and t >= it - ant_sec:
        dt_imp = t - it
        imp_vis = arrive_ease(clamp((dt_imp + ant_sec) / 0.18, 0.0, 1.0)) * (1.0 - exit_p)
        sc = overshoot_scale(dt_imp, ant_dur=ant_sec, snap_dur=0.22)
        im_font = fonts["impact_lg"] if len(impact_txt) <= 10 else fonts["impact_md"]
        iw, ih = measure_text(draw, impact_txt, im_font)

        # Render crisp impact glyph on compact temp RGBA canvas for smooth scaling + reflection
        pad = 80
        tmp = Image.new("RGBA", (iw + pad * 2, ih + pad * 2), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        is_crimson = "crimson" in style
        core_col = (242, 34, 42, int(252 * imp_vis)) if is_crimson else (252, 246, 240, int(252 * imp_vis))
        td.text((pad, pad), impact_txt, font=im_font, fill=core_col)

        nw = max(2, int(tmp.width * sc))
        nh = max(2, int(tmp.height * sc))
        scaled = tmp.resize((nw, nh), Image.Resampling.LANCZOS)
        ix = (W - nw) // 2
        iy = impact_y - pad + int((1.0 - arrive_ease(clamp(dt_imp / 0.18, 0.0, 1.0))) * 18)

        # Ghost vertical trail echo on crimson_echo / ivory_echo during entrance
        if "echo" in style and 0.0 <= dt_imp <= 0.36:
            echo_alpha = 0.28 * (1.0 - dt_imp / 0.36) * imp_vis
            echo = scaled.copy()
            r_c, g_c, b_c, a_c = echo.split()
            a_c = a_c.point(lambda v: int(v * echo_alpha))
            echo = Image.merge("RGBA", (r_c, g_c, b_c, a_c))
            overlay.alpha_composite(echo, (ix, iy - 32))

        overlay.alpha_composite(scaled, (ix, iy))

        # Crisp mirror floor reflection (dgf_38 "JHOOTH" style!)
        if style == "crimson_mirror":
            exact_bb = td.textbbox((pad, pad), impact_txt, font=im_font)
            text_bottom_in_tmp = exact_bb[3]
            line_y = int(iy + text_bottom_in_tmp * sc + 14)
            draw.line([(W * 0.22, line_y), (W * 0.78, line_y)], fill=(235, 42, 48, int(115 * imp_vis)), width=2)
            # Flipped & gradient-masked reflection anchored cleanly under baseline
            ref_crop = tmp.crop((0, exact_bb[1], tmp.width, exact_bb[3])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            rw = max(2, int(ref_crop.width * sc))
            rh = max(2, int(ref_crop.height * sc * 0.74))
            ref_res = ref_crop.resize((rw, rh), Image.Resampling.BILINEAR)
            arr_ref = np.array(ref_res)
            grad = np.linspace(0.32, 0.0, rh, dtype=np.float32)[:, None]
            arr_ref[:, :, 3] = (arr_ref[:, :, 3].astype(np.float32) * grad * imp_vis).astype(np.uint8)
            overlay.alpha_composite(Image.fromarray(arr_ref, "RGBA"), ((W - rw) // 2, line_y + 4))

    # 3) Optional subtle tail word beneath
    if sub_tail and t >= it + 0.25:
        tp = arrive_ease(clamp((t - (it + 0.25)) / 0.20, 0.0, 1.0)) * (1.0 - exit_p)
        tf = fonts["serif_sm"]
        tw, _ = measure_text(draw, sub_tail, tf)
        ty = impact_y + (205 if style == "crimson_mirror" else 160)
        draw.text(((W - tw) // 2, ty), sub_tail, font=tf, fill=(224, 212, 206, int(215 * tp)))

    # Alpha-blend crisp typography + subtle red/warm halo onto base_rgb
    ov_np = np.array(overlay, dtype=np.float32)
    alpha = ov_np[:, :, 3:4] / 255.0
    ov_rgb = ov_np[:, :, :3]
    out = base_rgb.astype(np.float32) * (1.0 - alpha) + ov_rgb * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------- Master Frame Generator ----------
def render_frame(frame_idx: int, spec: dict, beat_env: np.ndarray, dust: dict, fonts: dict, grain_rng: np.random.Generator) -> np.ndarray:
    fps = spec["fps"]
    t = frame_idx / fps
    dur = float(spec["duration"])
    beat_pulse = float(beat_env[frame_idx])
    ant_sec = float(spec["motion_physics"]["anticipation_sec"])

    # Determine current scene
    scene = spec["scenes"][-1]
    for sc in spec["scenes"]:
        if sc["start"] <= t < sc["end"]:
            scene = sc
            break
    sc_prog = clamp((t - scene["start"]) / max(0.1, scene["end"] - scene["start"]), 0.0, 1.0)
    light_gain = float(scene["light_gain"]) * (0.94 + 0.14 * beat_pulse)

    # Smooth pendulum angle (damped natural swing + subtle kick pulse)
    period = float(spec["motion_physics"]["pendulum_period_sec"])
    swing_deg = 4.6 * math.sin(2.0 * math.pi * t / period) + 1.1 * beat_pulse * math.sin(t * 9.0)

    # PyCairo vector surface
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # 1. Pure obsidian void backdrop with subtle vignette warmth in center
    ctx.set_source_rgb(4 / 255.0, 1 / 255.0, 2 / 255.0)
    ctx.paint()
    bg_rad = cairo.RadialGradient(W * 0.5, H * 0.55, 40, W * 0.5, H * 0.55, 1080)
    bg_rad.add_color_stop_rgba(0.0, 0.11, 0.015, 0.02, 0.55)
    bg_rad.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(bg_rad)
    ctx.paint()

    # 2. Scene symbolic art + single focal lighting (@getkeyframes Lesson 2 + @lokilevelup)
    sym = scene["symbol"]
    if sym in ("slumped_chair_lamp", "rim_silhouette_rings"):
        if sym == "rim_silhouette_rings":
            draw_crimson_sonar_rings(ctx, W * 0.5, 1340, t, beat_pulse, alpha_scale=clamp(sc_prog * 4.0, 0.0, 1.0))
        else:
            # Subtle faint ring pulse during intense emotional dialogue lines
            if 5.8 <= t <= 10.8:
                draw_crimson_sonar_rings(ctx, W * 0.5, 1340, t, beat_pulse, alpha_scale=0.35 * arrive_ease((t - 5.8) / 1.5))
        draw_volumetric_lamp_and_dust(ctx, t, swing_deg, light_gain, dust, bulb_y=790.0)
        breath = 0.5 + 0.5 * math.sin(t * 2.1)
        draw_slumped_chair_silhouette(ctx, W * 0.5, 1620.0, beat_pulse, breath, alpha=1.0)
    elif sym == "diverging_roads":
        draw_volumetric_lamp_and_dust(ctx, t, swing_deg * 0.6, light_gain * 0.74, dust, bulb_y=770.0)
        draw_diverging_roads_scene(ctx, W * 0.5, 950.0, sc_prog, beat_pulse)
    elif sym == "fate_palm_embers":
        draw_volumetric_lamp_and_dust(ctx, t, swing_deg * 0.5, light_gain * 0.68, dust, bulb_y=760.0)
        draw_fate_palm_scene(ctx, W * 0.5, 1300.0, sc_prog, beat_pulse)
    elif sym == "roman_clock_crack":
        draw_cracked_roman_clock(ctx, W * 0.5, 1140.0, t, sc_prog, beat_pulse)
    elif sym == "distant_skyline_lamp":
        draw_volumetric_lamp_and_dust(ctx, t, swing_deg, light_gain * 0.85, dust, bulb_y=760.0)
        draw_skyline_farewell_scene(ctx, W * 0.5, 1460.0, sc_prog, beat_pulse)

    # Convert BGRA Cairo buffer -> RGB uint8
    buf = np.ndarray(shape=(H, W, 4), dtype=np.uint8, buffer=surface.get_data())
    rgb = buf[:, :, 2::-1].copy()

    # 3. Active Kinetic Dual-Contrast Lyric Beat
    for beat in spec["lyric_beats"]:
        if beat["start"] <= t <= beat["end"]:
            rgb = render_beat_typography(rgb, t, beat, fonts, ant_sec)
            break

    # 4. Cinematic Half-Res Specular Bloom (makes red rim light, lamp core, and glow text pop!)
    small = cv2.resize(rgb, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    # Threshold bright pixels (>85) so dark void stays pure obsidian black!
    bright = np.maximum(0.0, small - 85.0) / 170.0
    bloom_s = cv2.GaussianBlur(bright, (0, 0), sigmaX=11.0, sigmaY=11.0) * 105.0
    bloom = cv2.resize(bloom_s, (W, H), interpolation=cv2.INTER_LINEAR)
    final_f = rgb.astype(np.float32) + bloom

    # Subtle fade-in / fade-out at edges
    if t < 0.35:
        final_f *= arrive_ease(t / 0.35)
    elif t > dur - 0.45:
        final_f *= (1.0 - leave_ease((t - (dur - 0.45)) / 0.45))

    # Fine organic film grain (seeded per frame, fast int16)
    noise = grain_rng.integers(-3, 4, size=(H, W, 1), dtype=np.int16)
    final_u8 = np.clip(final_f.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return final_u8


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-frames", action="store_true", help="Render 6 key inspection frames only")
    args = parser.parse_args()

    spec = json.loads((BASE_DIR / "spec.json").read_text(encoding="utf-8"))
    master_wav = BASE_DIR / "audio" / "master.wav"
    if not master_wav.exists():
        print("Missing audio/master.wav — run build_audio.py first!", file=sys.stderr)
        sys.exit(1)

    fps = int(spec["fps"])
    total_frames = int(round(float(spec["duration"]) * fps))
    beat_env = load_beat_envelope(master_wav, fps, total_frames)
    dust = init_dust(65)
    fonts = load_fonts(spec)
    grain_rng = np.random.default_rng(101)

    out_dir = BASE_DIR / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.preview_frames:
        test_times = [1.5, 11.4, 15.8, 22.0, 25.9, 29.8]
        for tt in test_times:
            idx = min(total_frames - 1, int(tt * fps))
            img = render_frame(idx, spec, beat_env, dust, fonts, grain_rng)
            p = out_dir / f"preview_{tt:.1f}s.jpg"
            Image.fromarray(img).save(p, quality=92)
            print(f"Saved preview frame: {p}")
        return

    out_mp4 = out_dir / "film_downers_at_dusk.mp4"
    cover_jpg = out_dir / "cover.jpg"

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    cover_idx = int(11.4 * fps)

    for idx in range(total_frames):
        frame = render_frame(idx, spec, beat_env, dust, fonts, grain_rng)
        if idx == cover_idx:
            Image.fromarray(frame).save(cover_jpg, quality=94)
        proc.stdin.write(frame.tobytes())
        if idx % 150 == 0:
            print(f"Rendered {idx}/{total_frames} frames ({idx/total_frames*100:.0f}%)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print(proc.stderr.read().decode("utf-8", errors="ignore"), file=sys.stderr)
        sys.exit(rc)

    print(f"Render complete -> {out_mp4} ({total_frames} frames @ {fps}fps)")


if __name__ == "__main__":
    main()
