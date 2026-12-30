#!/usr/bin/env python3
"""
Blender 4.2.23 LTS 3D Voxel / Minecraft-Style Cinema Engine (v2):
  - Crisp 16x16 pixel-art Image Textures (`Closest` interpolation, Box projection)
  - Stepped voxel mountains, reflective water river, stone-brick arched railway bridge
  - Detailed multi-block Voxel Steam Train + puffing smoke cubes
  - Volumetric golden-hour atmosphere + AgX Medium High Contrast + FOG_GLOW
  - High-contrast 3D extruded lyrics with dark obsidian backing plate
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


def make_pixel_mat(name, tex_path, roughness=0.85, metallic=0.0, bump_strength=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    coord = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(tex_path))
    tex.interpolation = "Closest"
    tex.projection = "BOX"
    tex.projection_blend = 0.0
    nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_mat(name, base=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.85, emissive=(0.0, 0.0, 0.0, 1.0), em_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return mat


def add_cube(name, loc, scale, mat, bevel=0.015):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 1
    obj.data.materials.append(mat)
    return obj


def build_voxel_world(tex_dir: Path):
    mat_grass = make_pixel_mat("VoxelGrass", tex_dir / "grass.png", roughness=0.88)
    mat_dirt = make_pixel_mat("VoxelDirt", tex_dir / "dirt.png", roughness=0.92)
    mat_stone = make_pixel_mat("VoxelStone", tex_dir / "stone.png", roughness=0.78, bump_strength=0.25)
    mat_wood = make_pixel_mat("VoxelWood", tex_dir / "wood.png", roughness=0.82)
    mat_leaf = make_pixel_mat("VoxelLeaf", tex_dir / "leaves.png", roughness=0.80)
    mat_rail = make_mat("VoxelRail", (0.62, 0.65, 0.70, 1.0), metallic=0.92, roughness=0.22)
    mat_water = make_mat("VoxelWater", (0.04, 0.22, 0.34, 1.0), metallic=0.15, roughness=0.06)
    mat_cloud = make_mat("VoxelCloud", (1.0, 0.96, 0.90, 1.0), roughness=0.95, emissive=(1.0, 0.92, 0.80, 1.0), em_strength=0.25)

    # Reflective river water plane at z=0.0
    bpy.ops.mesh.primitive_plane_add(size=100.0, location=(0.0, 22.0, 0.0))
    water = bpy.context.active_object
    water.name = "VoxelRiverWater"
    water.data.materials.append(mat_water)

    # Stone-brick arched railway bridge at z=1.55 along x=0
    add_cube("BridgeDeck", (0.0, 22.0, 1.45), (2.3, 64.0, 0.35), mat_stone, bevel=0.015)
    add_cube("Rail_L", (-0.52, 22.0, 1.72), (0.10, 64.0, 0.10), mat_rail, bevel=0.008)
    add_cube("Rail_R", (0.52, 22.0, 1.72), (0.10, 64.0, 0.10), mat_rail, bevel=0.008)

    rng = random.Random(77)
    for y in range(-6, 54, 2):
        add_cube(f"Sleeper_{y}", (0.0, y, 1.65), (1.7, 0.32, 0.08), mat_wood, bevel=0.008)
        if y % 6 == 0:
            add_cube(f"BridgePier_{y}", (0.0, y, 0.65), (1.9, 1.1, 1.35), mat_stone, bevel=0.015)

        # Stepped voxel mountains & forests on both sides of the river
        for side in (-1, 1):
            bank_x = side * 4.8
            add_cube(f"Bank_{y}_{side}", (bank_x, y, 0.35), (3.2, 2.0, 0.8), mat_dirt, bevel=0.015)
            add_cube(f"BankTop_{y}_{side}", (bank_x, y, 0.85), (3.2, 2.0, 0.28), mat_grass, bevel=0.015)

            # Stepped mountain terraces
            m_h = rng.choice([2, 3, 4, 5])
            mx = side * rng.uniform(8.2, 11.5)
            for lvl in range(m_h):
                mat_m = mat_grass if lvl == m_h - 1 else (mat_stone if lvl < 2 else mat_dirt)
                add_cube(f"Mtn_{y}_{side}_{lvl}", (mx, y, 0.5 + lvl * 1.0), (4.2 - lvl * 0.4, 2.1, 1.0), mat_m, bevel=0.015)

            # Voxel oak trees on banks
            if rng.random() < 0.52:
                tx = side * rng.uniform(3.8, 5.8)
                ty = y + rng.uniform(-0.5, 0.5)
                th = rng.choice([2.0, 2.6, 3.2])
                add_cube(f"Trunk_{y}_{side}", (tx, ty, 0.95 + th * 0.5), (0.6, 0.6, th), mat_wood, bevel=0.015)
                add_cube(f"Leaf1_{y}_{side}", (tx, ty, 0.95 + th + 0.5), (2.2, 2.2, 1.2), mat_leaf, bevel=0.02)
                add_cube(f"Leaf2_{y}_{side}", (tx, ty, 0.95 + th + 1.3), (1.3, 1.3, 0.8), mat_leaf, bevel=0.02)

    clouds = []
    for i in range(10):
        cx = rng.uniform(-9.0, 9.0)
        cy = rng.uniform(6.0, 48.0)
        cz = rng.uniform(7.5, 10.5)
        c = add_cube(f"Cloud_{i}", (cx, cy, cz), (rng.uniform(2.6, 4.6), rng.uniform(1.6, 2.8), 0.55), mat_cloud, bevel=0.02)
        clouds.append((c, cx, cy, cz))
    return clouds


def build_voxel_train():
    mat_red = make_mat("TrainRed", (0.58, 0.10, 0.09, 1.0), roughness=0.42)
    mat_dark = make_mat("TrainDark", (0.07, 0.08, 0.10, 1.0), metallic=0.72, roughness=0.30)
    mat_gold = make_mat("TrainGold", (0.90, 0.68, 0.22, 1.0), metallic=0.88, roughness=0.22)
    mat_lamp = make_mat("TrainLamp", (1.0, 0.85, 0.55, 1.0), emissive=(1.0, 0.82, 0.45, 1.0), em_strength=8.0)
    mat_smoke = make_mat("VoxelSmoke", (0.90, 0.88, 0.86, 1.0), roughness=0.95)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 1.68))
    train = bpy.context.active_object
    train.name = "VoxelTrainRoot"

    parts = [
        add_cube("LocoBody", (0.0, 0.0, 2.48), (1.35, 3.0, 1.15), mat_red),
        add_cube("LocoCab", (0.0, -0.95, 3.35), (1.42, 1.15, 1.10), mat_dark),
        add_cube("LocoChimney", (0.0, 1.05, 3.40), (0.38, 0.38, 0.75), mat_dark),
        add_cube("LocoTrim", (0.0, 1.52, 2.48), (1.40, 0.12, 0.25), mat_gold),
        add_cube("LocoLamp", (0.0, 1.56, 2.82), (0.32, 0.10, 0.32), mat_lamp),
        add_cube("CoachBody", (0.0, -3.55, 2.68), (1.35, 3.2, 1.45), mat_red),
        add_cube("CoachRoof", (0.0, -3.55, 3.48), (1.45, 3.3, 0.22), mat_dark),
    ]
    for p in parts:
        p.parent = train

    puffs = []
    for i in range(10):
        pf = add_cube(f"Smoke_{i}", (0.0, 1.05, 3.85), (0.35, 0.35, 0.35), mat_smoke, bevel=0.03)
        puffs.append(pf)
    return train, puffs


def build_lyrics(lyric_specs, font_bold, font_italic):
    mat_top = make_mat("LyricTop", (0.98, 0.96, 0.92, 1.0), metallic=0.1, roughness=0.25, emissive=(1.0, 0.96, 0.90, 1.0), em_strength=1.5)
    mat_main = make_mat("LyricMain", (1.0, 0.80, 0.35, 1.0), metallic=0.2, roughness=0.20, emissive=(1.0, 0.78, 0.30, 1.0), em_strength=2.1)
    mat_plate = make_mat("LyricPlate", (0.02, 0.02, 0.03, 1.0), roughness=0.90)

    f_b = bpy.data.fonts.load(font_bold)
    f_i = bpy.data.fonts.load(font_italic)

    items = []
    for idx, sp in enumerate(lyric_specs):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=sp["pos"])
        root = bpy.context.active_object
        root.name = f"VoxelLyric_{idx}"

        # Dark high-contrast backing bar behind floating 3D text
        plate = add_cube(f"LyricPlate_{idx}", (0.0, 0.14, 0.08), (3.8, 0.04, 0.95), mat_plate, bevel=0.01)
        plate.parent = root

        for txt, z_off, sz, use_it, mat in [
            (sp["line1"], 0.24, 0.23, True, mat_top),
            (sp["line2"], -0.06, 0.29, False, mat_main),
        ]:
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
    scene.view_settings.look = "AgX - Medium High Contrast"

    # Golden-Hour Sky + Volumetric Atmosphere
    world = bpy.data.worlds.new("VoxelSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(11.0)
    sky.sun_rotation = math.radians(28.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.65

    out_node = nt.nodes.get("World Output")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (1.0, 0.86, 0.68, 1.0)
    vol.inputs["Density"].default_value = 0.012
    vol.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(vol.outputs["Volume"], out_node.inputs["Volume"])

    bpy.ops.object.light_add(type="SUN", location=(6.0, -4.0, 10.0))
    sun = bpy.context.active_object
    sun.data.energy = 3.8
    sun.data.color = (1.0, 0.82, 0.58)
    sun.rotation_euler = (math.radians(68), math.radians(14), math.radians(-32))

    # Compositor FOG_GLOW
    scene.use_nodes = True
    cnt = scene.node_tree
    rl = cnt.nodes.get("Render Layers")
    comp = cnt.nodes.get("Composite")
    glare = cnt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.threshold = 1.15
    glare.size = 6
    cnt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cnt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    clouds = build_voxel_world(Path(cfg["tex_dir"]))
    train, puffs = build_voxel_train()
    lyric_items = build_lyrics(cfg["lyrics"], cfg["font_bold"], cfg["font_italic"])

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 4.0, 3.0))
    cam_tgt = bpy.context.active_object
    bpy.ops.object.camera_add(location=(2.8, -4.2, 3.4))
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

        ty = -2.0 + 34.0 * p
        train.location = (0.0, ty, 0.02 * math.sin(t * 18.0))
        cam.location = (2.7 + 0.35 * math.sin(t * 0.5), ty - 4.8, 3.35 + 0.12 * math.sin(t * 0.7))
        cam_tgt.location = (0.0, ty + 3.4, 3.05)

        for i, pf in enumerate(puffs):
            age = ((t * 1.4 + i * 0.22) % 1.8) / 1.8
            pf.location = (0.15 * math.sin(age * 6.0 + i), ty + 1.05 - age * 1.8, 3.85 + age * 2.8)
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
                root.location = (0.0, ty + 4.8, 4.45 + 0.05 * math.sin(t * 2.2))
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
