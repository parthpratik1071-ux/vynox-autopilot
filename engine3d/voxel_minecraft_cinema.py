#!/usr/bin/env python3
"""
Blender 4.2.23 LTS 3D Voxel / Minecraft-Style Music & Lyrics Cinema Engine
  - Blocky voxel terrain, oak trees, drifting voxel clouds, wooden sleepers & iron rails
  - Animated 3D Voxel Steam Train with puffing voxel smoke cubes
  - Warm golden-hour sunlight + EEVEE Next
  - Central 3D extruded & beveled floating lyrics synced to audio FFT
"""

import json
import subprocess
import tempfile
from pathlib import Path

DEFAULT_BLENDER_BIN = Path("/home/pratik/.local/tools/blender/blender")

VOXEL_MINECRAFT_WORKER = r'''
import json
import math
import random
import sys
from pathlib import Path

import bpy


def make_mat(name, base=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.85, emissive=(0.0, 0.0, 0.0, 1.0), em_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return mat


def add_cube(name, loc, scale, mat, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    obj.data.materials.append(mat)
    return obj


def build_voxel_world():
    mat_grass = make_mat("VoxelGrass", (0.20, 0.52, 0.16, 1.0), roughness=0.88)
    mat_dirt = make_mat("VoxelDirt", (0.28, 0.18, 0.11, 1.0), roughness=0.92)
    mat_wood = make_mat("VoxelWood", (0.34, 0.21, 0.12, 1.0), roughness=0.85)
    mat_leaf = make_mat("VoxelLeaf", (0.14, 0.42, 0.14, 1.0), roughness=0.82)
    mat_rail = make_mat("VoxelRail", (0.55, 0.58, 0.62, 1.0), metallic=0.88, roughness=0.28)
    mat_cloud = make_mat("VoxelCloud", (0.96, 0.94, 0.90, 1.0), roughness=0.95, emissive=(1.0, 0.95, 0.88, 1.0), em_strength=0.35)

    # Ground base + stepped voxel hillside
    add_cube("GroundBase", (0.0, 22.0, -0.5), (36.0, 64.0, 1.0), mat_grass, bevel=0.02)
    rng = random.Random(77)
    for y in range(-6, 54, 2):
        # Railway sleepers + rails along x=0
        add_cube(f"Sleeper_{y}", (0.0, y, 0.04), (1.7, 0.35, 0.08), mat_wood, bevel=0.01)
        # Flanking voxel trees
        for side in (-1, 1):
            if rng.random() < 0.55:
                tx = side * rng.uniform(3.4, 8.5)
                ty = y + rng.uniform(-0.6, 0.6)
                th = rng.choice([2.4, 3.0, 3.6])
                add_cube(f"Trunk_{y}_{side}", (tx, ty, th * 0.5), (0.65, 0.65, th), mat_wood, bevel=0.02)
                add_cube(f"Leaf1_{y}_{side}", (tx, ty, th + 0.55), (2.2, 2.2, 1.3), mat_leaf, bevel=0.03)
                add_cube(f"Leaf2_{y}_{side}", (tx, ty, th + 1.45), (1.4, 1.4, 0.9), mat_leaf, bevel=0.03)
            # Small voxel hill blocks
            if rng.random() < 0.35:
                hx = side * rng.uniform(5.0, 12.0)
                add_cube(f"Hill_{y}_{side}", (hx, y, 0.5), (2.2, 2.2, 1.0), mat_dirt, bevel=0.02)
                add_cube(f"HillTop_{y}_{side}", (hx, y, 1.15), (2.0, 2.0, 0.35), mat_grass, bevel=0.02)

    add_cube("Rail_L", (-0.52, 22.0, 0.12), (0.10, 62.0, 0.10), mat_rail, bevel=0.01)
    add_cube("Rail_R", (0.52, 22.0, 0.12), (0.10, 62.0, 0.10), mat_rail, bevel=0.01)

    # Drifting voxel clouds
    clouds = []
    for i in range(12):
        cx = rng.uniform(-9.0, 9.0)
        cy = rng.uniform(4.0, 48.0)
        cz = rng.uniform(6.2, 9.5)
        c = add_cube(f"Cloud_{i}", (cx, cy, cz), (rng.uniform(2.4, 4.5), rng.uniform(1.6, 3.0), 0.65), mat_cloud, bevel=0.04)
        clouds.append((c, cx, cy, cz))
    return clouds


def build_voxel_train():
    mat_red = make_mat("TrainRed", (0.68, 0.14, 0.12, 1.0), roughness=0.45)
    mat_dark = make_mat("TrainDark", (0.10, 0.11, 0.13, 1.0), metallic=0.65, roughness=0.35)
    mat_gold = make_mat("TrainGold", (0.88, 0.66, 0.24, 1.0), metallic=0.85, roughness=0.25)
    mat_lamp = make_mat("TrainLamp", (1.0, 0.85, 0.55, 1.0), emissive=(1.0, 0.82, 0.45, 1.0), em_strength=6.0)
    mat_smoke = make_mat("VoxelSmoke", (0.92, 0.92, 0.94, 1.0), roughness=0.95)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.0))
    train = bpy.context.active_object
    train.name = "VoxelTrainRoot"

    parts = [
        add_cube("LocoBody", (0.0, 0.0, 0.85), (1.35, 3.0, 1.15), mat_red),
        add_cube("LocoCab", (0.0, -0.95, 1.70), (1.42, 1.15, 1.10), mat_dark),
        add_cube("LocoChimney", (0.0, 1.05, 1.75), (0.38, 0.38, 0.75), mat_dark),
        add_cube("LocoTrim", (0.0, 1.52, 0.85), (1.40, 0.12, 0.25), mat_gold),
        add_cube("LocoLamp", (0.0, 1.56, 1.18), (0.32, 0.10, 0.32), mat_lamp),
        add_cube("CoachBody", (0.0, -3.55, 1.05), (1.35, 3.2, 1.45), mat_red),
        add_cube("CoachRoof", (0.0, -3.55, 1.85), (1.45, 3.3, 0.22), mat_dark),
    ]
    for p in parts:
        p.parent = train

    # Smoke puffs
    puffs = []
    for i in range(10):
        pf = add_cube(f"Smoke_{i}", (0.0, 1.05, 2.2), (0.35, 0.35, 0.35), mat_smoke, bevel=0.05)
        puffs.append(pf)
    return train, puffs


def build_lyrics(lyric_specs, font_bold, font_italic):
    mat_top = make_mat("LyricTop", (0.98, 0.96, 0.92, 1.0), metallic=0.1, roughness=0.3, emissive=(1.0, 0.95, 0.88, 1.0), em_strength=1.4)
    mat_main = make_mat("LyricMain", (1.0, 0.80, 0.38, 1.0), metallic=0.2, roughness=0.25, emissive=(1.0, 0.76, 0.32, 1.0), em_strength=1.8)

    f_b = bpy.data.fonts.load(font_bold)
    f_i = bpy.data.fonts.load(font_italic)

    items = []
    for idx, sp in enumerate(lyric_specs):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=sp["pos"])
        root = bpy.context.active_object
        root.name = f"VoxelLyric_{idx}"

        for l_idx, (txt, z_off, sz, use_it, mat) in enumerate([
            (sp["line1"], 0.24, 0.24, True, mat_top),
            (sp["line2"], -0.05, 0.30, False, mat_main),
        ]):
            if not txt:
                continue
            bpy.ops.object.text_add(location=(0.0, 0.0, z_off))
            tobj = bpy.context.active_object
            tobj.data.body = txt
            tobj.data.font = f_i if use_it else f_b
            tobj.data.size = sz
            tobj.data.align_x = "CENTER"
            tobj.data.align_y = "CENTER"
            tobj.data.extrude = 0.045
            tobj.data.bevel_depth = 0.004
            tobj.rotation_euler = (math.radians(90), 0.0, 0.0)
            tobj.data.materials.append(mat)
            tobj.parent = root
        items.append({"root": root, "spec": sp})
    return items


def main():
    cfg = json.loads(Path(sys.argv[-1]).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = cfg.get("samples", 6)
    scene.render.resolution_x = cfg["width"]
    scene.render.resolution_y = cfg["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = cfg["fps"]
    scene.frame_start = 1
    total_frames = int(round(cfg["fps"] * cfg["duration"]))
    scene.frame_end = total_frames
    scene.view_settings.view_transform = "AgX"

    # Warm Golden-Hour Sky
    world = bpy.data.worlds.new("VoxelSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(16.0)
    sky.sun_rotation = math.radians(35.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85

    bpy.ops.object.light_add(type="SUN", location=(6.0, -4.0, 10.0))
    sun = bpy.context.active_object
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.88, 0.72)
    sun.rotation_euler = (math.radians(58), math.radians(12), math.radians(-28))

    clouds = build_voxel_world()
    train, puffs = build_voxel_train()
    lyric_items = build_lyrics(cfg["lyrics"], cfg["font_bold"], cfg["font_italic"])

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 4.0, 1.5))
    cam_tgt = bpy.context.active_object
    bpy.ops.object.camera_add(location=(2.8, -4.2, 2.2))
    cam = bpy.context.active_object
    cam.data.lens = 36.0
    trk = cam.constraints.new("TRACK_TO")
    trk.target = cam_tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.camera = cam

    fft = cfg["fft"]
    fps = cfg["fps"]

    def on_frame(scn):
        f = scn.frame_current
        t = (f - 1) / fps
        p = (f - 1) / max(1, total_frames - 1)
        f_idx = max(0, min(len(fft["bass"]) - 1, f - 1))
        bass = fft["bass"][f_idx]

        # Train chugs forward along Y
        ty = -2.0 + 34.0 * p
        train.location = (0.0, ty, 0.02 * math.sin(t * 18.0))
        cam.location = (2.6 + 0.4 * math.sin(t * 0.5), ty - 4.8, 2.15 + 0.15 * math.sin(t * 0.7))
        cam_tgt.location = (0.0, ty + 3.2, 1.85)

        # Puffing voxel smoke cubes
        for i, pf in enumerate(puffs):
            age = ((t * 1.4 + i * 0.22) % 1.8) / 1.8
            pf.location = (0.15 * math.sin(age * 6.0 + i), ty + 1.05 - age * 1.8, 2.25 + age * 2.8)
            sc = 0.28 + 0.55 * age
            pf.scale = (sc, sc, sc)

        for i, (c, cx, cy, cz) in enumerate(clouds):
            c.location = (cx + t * 0.18 * (1 if i % 2 == 0 else -1), cy, cz)

        for item in lyric_items:
            root = item["root"]
            sp = item["spec"]
            vis = (sp["start"] <= t <= sp["end"])
            root.hide_render = not vis
            for ch in root.children:
                ch.hide_render = not vis
            if vis:
                u = min(1.0, (t - sp["start"]) / 0.28)
                ease = 1.0 - (1.0 - u) ** 3
                root.location = (0.0, ty + 4.8, 3.05 + 0.06 * math.sin(t * 2.2))
                sc = (0.85 + 0.15 * ease) * (1.0 + 0.03 * bass)
                root.scale = (sc, sc, sc)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)

    Path(cfg["frames_dir"]).mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(Path(cfg["frames_dir"]) / "frame_")
    scene.render.image_settings.file_format = "PNG"
    on_frame(scene)
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
'''


def run_voxel_blender(cfg: dict, blender_bin: Path = DEFAULT_BLENDER_BIN) -> None:
    import os
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        worker_py = td_p / "voxel_mc_worker.py"
        cfg_json = td_p / "cfg.json"
        xdg_dir = td_p / "xdg"
        xdg_dir.mkdir(parents=True, exist_ok=True)
        worker_py.write_text(VOXEL_MINECRAFT_WORKER, encoding="utf-8")
        cfg_json.write_text(json.dumps(cfg), encoding="utf-8")
        env = os.environ.copy()
        env["XDG_RUNTIME_DIR"] = str(xdg_dir)
        env["DBUS_SESSION_BUS_ADDRESS"] = ""
        subprocess.run(
            [str(blender_bin), "-b", "--factory-startup", "--python", str(worker_py), "--", str(cfg_json)],
            check=True,
            env=env,
        )
