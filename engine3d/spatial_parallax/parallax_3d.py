#!/usr/bin/env python3
"""
Engine B: Neural 3D Depth-Mesh & Spatial Camera Parallax Engine
Uses Depth Anything V2 Small (ONNX Runtime) for dense neural Z-depth extraction,
multi-layer disocclusion-aware 3D parallax projection, and cinematic Z-depth bokeh.
"""

import math
import os
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

WEIGHTS_PATH = Path(__file__).resolve().parent / "weights" / "depth_anything_v2_small_q.onnx"
_ORT_SESSION = None


def _get_session() -> ort.InferenceSession:
    global _ORT_SESSION
    if _ORT_SESSION is None:
        if not WEIGHTS_PATH.exists():
            raise FileNotFoundError(f"Depth model weights not found: {WEIGHTS_PATH}")
        _ORT_SESSION = ort.InferenceSession(str(WEIGHTS_PATH), providers=["CPUExecutionProvider"])
    return _ORT_SESSION


def estimate_depth_map(img_bgr: np.ndarray, target_short_side: int = 392) -> np.ndarray:
    """
    Runs Depth Anything V2 Small ONNX on CPU to produce a razor-sharp normalized Z-depth map.
    Returns float32 array (H, W) in [0.05, 1.0], where 1.0 = closest foreground, 0.05 = far background.
    """
    h, w = img_bgr.shape[:2]
    sess = _get_session()

    # Preserve aspect ratio while aligning dimensions to multiples of 14
    scale = target_short_side / min(h, w)
    in_w = max(14, int(round((w * scale) / 14)) * 14)
    in_h = max(14, int(round((h * scale) / 14)) * 14)

    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (in_w, in_h), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    tensor = ((resized - mean) / std).transpose(2, 0, 1)[None, ...]

    raw_depth = sess.run(None, {sess.get_inputs()[0].name: tensor})[0].squeeze()
    depth_full = cv2.resize(raw_depth.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)

    d_min, d_max = float(depth_full.min()), float(depth_full.max())
    norm = (depth_full - d_min) / (d_max - d_min + 1e-6)
    norm = np.clip(norm, 0.0, 1.0)

    # Edge-preserving bilateral smooth to suppress subtle quantization noise
    norm_u8 = (norm * 255).astype(np.uint8)
    refined = cv2.bilateralFilter(norm_u8, d=9, sigmaColor=35, sigmaSpace=35).astype(np.float32) / 255.0
    return 0.05 + 0.95 * refined


def save_depth_image(depth_map: np.ndarray, out_path: str | Path) -> Path:
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    d_norm = (depth_map - depth_map.min()) / (depth_map.max() - depth_map.min() + 1e-6)
    cv2.imwrite(str(out_p), (d_norm * 255).astype(np.uint8))
    return out_p


def _build_3d_layers(img_bgr: np.ndarray, depth_map: np.ndarray):
    """
    Splits scene into 3 depth-ordered layers (background, midground, foreground)
    and inpaints occluded gaps behind higher layers so 3D camera parallax never tears edges.
    """
    t1 = float(np.quantile(depth_map, 0.40))
    t2 = float(np.quantile(depth_map, 0.72))

    # Masks with soft feathering for seamless compositing
    fg_raw = (depth_map >= t2).astype(np.uint8) * 255
    mg_raw = ((depth_map >= t1) & (depth_map < t2)).astype(np.uint8) * 255

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    # Dilate mask slightly for inpainting hidden background behind subjects
    fg_hole = cv2.dilate(fg_raw, kernel, iterations=2)
    mg_hole = cv2.dilate(cv2.bitwise_or(fg_raw, mg_raw), kernel, iterations=2)

    bg_clean = cv2.inpaint(img_bgr, mg_hole, inpaintRadius=7, flags=cv2.INPAINT_TELEA)
    mg_clean = cv2.inpaint(img_bgr, fg_hole, inpaintRadius=5, flags=cv2.INPAINT_TELEA)

    fg_alpha = cv2.GaussianBlur(fg_raw.astype(np.float32) / 255.0, (9, 9), 2.5)[..., None]
    mg_alpha = cv2.GaussianBlur(cv2.bitwise_or(fg_raw, mg_raw).astype(np.float32) / 255.0, (9, 9), 2.5)[..., None]

    # Mean depth per layer for clean 3D perspective sorting
    d_bg = float(np.mean(depth_map[depth_map < t1])) if np.any(depth_map < t1) else 0.15
    d_mg = float(np.mean(depth_map[(depth_map >= t1) & (depth_map < t2)])) if np.any((depth_map >= t1) & (depth_map < t2)) else 0.50
    d_fg = float(np.mean(depth_map[depth_map >= t2])) if np.any(depth_map >= t2) else 0.85

    return {
        "bg": (bg_clean, d_bg),
        "mg": (mg_clean, mg_alpha, d_mg),
        "fg": (img_bgr, fg_alpha, d_fg),
    }


def render_3d_parallax(
    img_bgr: np.ndarray,
    depth_map: np.ndarray,
    motion_type: str = "orbit_dolly",
    duration: float = 5.0,
    fps: int = 30,
    out_path: str | Path = "parallax_output.mp4",
    out_size: tuple[int, int] = (1080, 1920),
    bokeh_strength: float = 0.0,
) -> Path:
    """
    Renders true multi-layer 3D spatial parallax with depth-ordered occlusion & optional Z-bokeh.
    """
    out_w, out_h = out_size
    if (img_bgr.shape[1], img_bgr.shape[0]) != (out_w, out_h):
        # Aspect-fill resize so output is crisp 1080x1920
        ih, iw = img_bgr.shape[:2]
        sc = max(out_w / iw, out_h / ih)
        nw, nh = int(iw * sc), int(ih * sc)
        img_bgr = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        depth_map = cv2.resize(depth_map, (nw, nh), interpolation=cv2.INTER_CUBIC)
        ox, oy = (nw - out_w) // 2, (nh - out_h) // 2
        img_bgr = img_bgr[oy:oy + out_h, ox:ox + out_w].copy()
        depth_map = depth_map[oy:oy + out_h, ox:ox + out_w].copy()

    h, w = img_bgr.shape[:2]
    total_frames = int(round(duration * fps))
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    temp_mp4 = str(out_p).replace(".mp4", "_temp.mp4")

    layers = _build_3d_layers(img_bgr, depth_map)
    bg_img, d_bg = layers["bg"]
    mg_img, mg_alpha, d_mg = layers["mg"]
    fg_img, fg_alpha, d_fg = layers["fg"]

    # Optional shallow depth-of-field background softening
    if bokeh_strength > 0:
        k = max(3, int(bokeh_strength * 15) | 1)
        bg_img = cv2.GaussianBlur(bg_img, (k, k), 0)

    # Precompute pixel grid
    y_grid, x_grid = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2.0, h / 2.0

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(temp_mp4, fourcc, fps, (w, h))

    print(f"🎥 Engine B rendering {total_frames} frames @ {fps}fps ({motion_type})...")

    for frame_idx in range(total_frames):
        p = frame_idx / max(1, total_frames - 1)
        t = frame_idx / fps

        if motion_type == "orbit_dolly":
            zoom = 0.09 * p
            sx = 48.0 * math.sin(p * math.pi)
            sy = -18.0 * p + 6.0 * math.cos(t * 1.4)
        elif motion_type == "orbit_left":
            zoom = 0.04 * math.sin(p * math.pi)
            sx = 62.0 * (p - 0.5)
            sy = 8.0 * math.sin(p * 2 * math.pi)
        elif motion_type == "dolly_in":
            zoom = 0.11 * p
            sx = 14.0 * math.sin(t * 1.1)
            sy = -12.0 * p
        elif motion_type == "crane_up":
            zoom = 0.05 * p
            sx = 10.0 * math.sin(p * math.pi)
            sy = -48.0 * p
        else:  # handheld_3d
            zoom = 0.06 * p
            sx = 34.0 * math.sin(p * 2.2 * math.pi)
            sy = 20.0 * math.cos(p * 1.8 * math.pi)

        # Keep subtle 1.03 base overscan so edges stay cleanly framed during parallax
        base_overscan = 0.03

        def warp_plane(src_img, depth_weight, extra_alpha=None):
            # Subtle per-pixel depth refinement within each plane
            z = np.clip(0.35 * depth_map + 0.65 * depth_weight, 0.05, 1.0)
            sc_map = 1.0 - base_overscan - (zoom * z)
            map_x = (x_grid - cx) * sc_map + cx - (sx * z)
            map_y = (y_grid - cy) * sc_map + cy - (sy * z)
            w_img = cv2.remap(src_img, map_x, map_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
            if extra_alpha is not None:
                w_alp = cv2.remap(extra_alpha, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
                return w_img, w_alp[..., None]
            return w_img

        w_bg = warp_plane(bg_img, d_bg)
        w_mg, w_mg_a = warp_plane(mg_img, d_mg, mg_alpha)
        w_fg, w_fg_a = warp_plane(fg_img, d_fg, fg_alpha)

        comp = w_bg.astype(np.float32) * (1.0 - w_mg_a) + w_mg.astype(np.float32) * w_mg_a
        comp = comp * (1.0 - w_fg_a) + w_fg.astype(np.float32) * w_fg_a
        writer.write(np.clip(comp, 0, 255).astype(np.uint8))

    writer.release()

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", temp_mp4,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            str(out_p),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    if os.path.exists(temp_mp4):
        os.remove(temp_mp4)

    print(f"✅ Engine B 3D Parallax MP4 ready: {out_p} ({os.path.getsize(out_p)} bytes)")
    return out_p


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 parallax_3d.py <image_path> [output.mp4] [motion_type]")
        sys.exit(1)
    img_path = sys.argv[1]
    out_mp4 = sys.argv[2] if len(sys.argv) > 2 else "output_3d_parallax.mp4"
    mot = sys.argv[3] if len(sys.argv) > 3 else "orbit_dolly"
    img = cv2.imread(img_path)
    if img is None:
        raise FileNotFoundError(f"Cannot load image: {img_path}")
    dmap = estimate_depth_map(img)
    render_3d_parallax(img, dmap, motion_type=mot, out_path=out_mp4)
