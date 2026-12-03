#!/usr/bin/env python3
"""
Vynox Dual-3D Cinema Studio (Permanent Local $0 3D Engine)
Combines:
- Engine A (vfx_mesh): Three.js WebGL skeletal .glb animation, PBR lighting, soft shadows, 3D particles
- Engine B (spatial_parallax): Depth Anything V2 ONNX neural 3D Z-depth + true 3D displaced mesh / multi-layer parallax
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import cv2

ENGINE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_ROOT.parent
VFX_DIR = ENGINE_ROOT / "vfx_mesh"
PARALLAX_DIR = ENGINE_ROOT / "spatial_parallax"

if str(PARALLAX_DIR) not in sys.path:
    sys.path.insert(0, str(PARALLAX_DIR))

from parallax_3d import estimate_depth_map, save_depth_image, render_3d_parallax


def extract_depth(image_path: str | Path, out_path: str | Path) -> Path:
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")
    dmap = estimate_depth_map(img)
    return save_depth_image(dmap, out_path)


def render_parallax_clip(
    image_path: str | Path,
    out_path: str | Path,
    motion_type: str = "orbit_dolly",
    duration: float = 5.0,
    fps: int = 30,
    bokeh_strength: float = 0.0,
) -> Path:
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")
    dmap = estimate_depth_map(img)
    return render_3d_parallax(
        img,
        dmap,
        motion_type=motion_type,
        duration=duration,
        fps=fps,
        out_path=out_path,
        bokeh_strength=bokeh_strength,
    )


def render_vfx_scene(config: dict) -> Path:
    """
    Runs Engine A (Three.js WebGL + Headless Chrome) optionally fused with Engine B's neural depth mesh.
    """
    cfg = dict(config)
    temp_depth_path = None
    temp_cfg_path = None

    try:
        # If bg is supplied and depth is 'auto', synthesize Depth Anything V2 map on the fly
        if cfg.get("bg") and cfg.get("depth") == "auto":
            bg_abs = Path(cfg["bg"])
            if not bg_abs.is_absolute():
                bg_abs = REPO_ROOT / bg_abs
            tmp_dir = REPO_ROOT / "engine3d" / ".tmp"
            tmp_dir.mkdir(parents=True, exist_ok=True)
            temp_depth_path = tmp_dir / f"depth_{bg_abs.stem}_{os.getpid()}.png"
            extract_depth(bg_abs, temp_depth_path)
            cfg["depth"] = str(temp_depth_path.relative_to(REPO_ROOT))

        tmp_dir = REPO_ROOT / "engine3d" / ".tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", suffix=".json", dir=tmp_dir, delete=False) as tf:
            json.dump(cfg, tf, indent=2)
            temp_cfg_path = tf.name

        res = subprocess.run(
            ["node", str(VFX_DIR / "render_vfx.mjs"), temp_cfg_path],
            cwd=str(REPO_ROOT),
            check=True,
        )
        out_p = Path(cfg.get("output", "engine3d/vfx_mesh/vfx_output.mp4"))
        if not out_p.is_absolute():
            out_p = REPO_ROOT / out_p
        return out_p
    finally:
        if temp_cfg_path and os.path.exists(temp_cfg_path):
            os.remove(temp_cfg_path)
        if temp_depth_path and temp_depth_path.exists():
            temp_depth_path.unlink()


def main():
    parser = argparse.ArgumentParser(description="Vynox Dual-3D Studio CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_depth = sub.add_parser("depth", help="Extract Depth Anything V2 3D depth map")
    p_depth.add_argument("image")
    p_depth.add_argument("--out", required=True)

    p_par = sub.add_parser("parallax", help="Engine B: Neural 3D Depth-Mesh Spatial Parallax")
    p_par.add_argument("image")
    p_par.add_argument("--motion", default="orbit_dolly", choices=["orbit_dolly", "orbit_left", "dolly_in", "crane_up", "handheld_3d"])
    p_par.add_argument("--duration", type=float, default=5.0)
    p_par.add_argument("--fps", type=int, default=30)
    p_par.add_argument("--bokeh", type=float, default=0.0)
    p_par.add_argument("--out", required=True)

    p_vfx = sub.add_parser("vfx", help="Engine A + B: Three.js 3D Skeletal + Depth-Mesh VFX")
    p_vfx.add_argument("--model", default=None, help="Path or filename in engine3d/vfx_mesh/models/ (e.g. Fox.glb)")
    p_vfx.add_argument("--anim", default="0", help="Animation index or name (e.g. Run, Walk, Survey, 0)")
    p_vfx.add_argument("--bg", default=None, help="Background image path")
    p_vfx.add_argument("--depth", default="auto", help="Depth map path, 'auto', or 'none'")
    p_vfx.add_argument("--duration", type=float, default=4.0)
    p_vfx.add_argument("--fps", type=int, default=30)
    p_vfx.add_argument("--camera", default="orbit_dolly")
    p_vfx.add_argument("--out", required=True)

    args = parser.parse_args()
    if args.cmd == "depth":
        p = extract_depth(args.image, args.out)
        print(f"✅ Depth map saved: {p}")
    elif args.cmd == "parallax":
        render_parallax_clip(args.image, args.out, args.motion, args.duration, args.fps, args.bokeh)
    elif args.cmd == "vfx":
        model_path = args.model
        if model_path and not os.path.exists(model_path):
            cand = VFX_DIR / "models" / model_path
            if cand.exists():
                model_path = str(cand.relative_to(REPO_ROOT))
        cfg = {
            "bg": args.bg,
            "depth": None if args.depth == "none" else args.depth,
            "duration": args.duration,
            "fps": args.fps,
            "cameraMode": args.camera,
            "output": args.out,
        }
        if model_path:
            anim_arg = args.anim
            mc = {
                "url": model_path,
                "targetHeight": 1.35,
                "startPos": [-0.8, 0.0, 0.4],
                "endPos": [0.8, 0.0, 1.4],
                "rotY": 0.9,
            }
            if anim_arg.isdigit():
                mc["animIndex"] = int(anim_arg)
            else:
                mc["animName"] = anim_arg
            cfg["models"] = [mc]
        render_vfx_scene(cfg)


if __name__ == "__main__":
    main()
