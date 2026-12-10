#!/usr/bin/env python3
"""
Blender 4.2.23 LTS Volumetric Cinema Engine (`engine3d/blender_cinema.py`)
Properly uses Blender's full production stack headless (`blender -b`):
  - Imports Sculta watertight PBR `.glb` assemblies (`bpy.ops.import_scene.gltf`)
  - Builds wet obsidian reflective puddle ground (procedural Noise -> Bump + Roughness)
  - Builds gothic monolith colonnade pillars + glowing particle embers
  - Sets up Principled Volume fog god-rays + Crimson/Amber Cinema Area & Spot lights
  - Configures 85mm camera with f/1.8 Depth-of-Field + Track-To orbital push
  - Animates independent gyroscopic ring rotations + levitating core glow
  - Wires Blender 4.2 Compositor (`Fog Glow` Glare + chromatic `LensDistortion`) + AgX
  - Saves editable `.blend` scene + renders 1080x1920 PNG sequence / MP4
"""

import json
import math
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_BLENDER_BIN = Path("/home/pratik/.local/tools/blender/blender")


BLENDER_WORKER_SCRIPT = r'''
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf_input(bsdf, name, val):
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = val


def build_wet_obsidian_floor(scene_col):
    bpy.ops.mesh.primitive_plane_add(size=42.0, location=(0.0, 0.0, -1.02))
    floor = bpy.context.active_object
    floor.name = "WetObsidianFloor"

    mat = bpy.data.materials.new("WetObsidianMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, "Base Color", (0.012, 0.010, 0.016, 1.0))
    set_bsdf_input(bsdf, "Metallic", 0.35)
    set_bsdf_input(bsdf, "Coat Weight", 0.65)
    set_bsdf_input(bsdf, "Coat Roughness", 0.04)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.6
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.58

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.025, 0.025, 0.025, 1.0)  # mirror puddle
    ramp.color_ramp.elements[1].position = 0.64
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)    # damp slate

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.02

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    floor.data.materials.append(mat)
    return floor


def build_monolith_colonnade():
    mat = bpy.data.materials.new("MonolithSlateMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf_input(bsdf, "Base Color", (0.022, 0.018, 0.028, 1.0))
    set_bsdf_input(bsdf, "Metallic", 0.72)
    set_bsdf_input(bsdf, "Roughness", 0.28)

    strip_mat = bpy.data.materials.new("PillarCrimsonStrip")
    strip_mat.use_nodes = True
    sbsdf = strip_mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf_input(sbsdf, "Base Color", (0.95, 0.12, 0.16, 1.0))
    set_bsdf_input(sbsdf, "Emission Color", (1.0, 0.14, 0.20, 1.0))
    set_bsdf_input(sbsdf, "Emission Strength", 6.5)

    specs = [
        (-2.6, 2.2, 2.6), (2.6, 2.2, 2.6),
        (-3.2, 5.2, 3.1), (3.2, 5.2, 3.1),
        (-2.2, 8.2, 3.5), (2.2, 8.2, 3.5),
    ]
    for i, (px, py, ph) in enumerate(specs):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, -1.02 + ph * 0.5))
        pil = bpy.context.active_object
        pil.name = f"MonolithPillar_{i+1}"
        pil.scale = (0.42, 0.42, ph)
        bev = pil.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.025
        bev.segments = 2
        pil.data.materials.append(mat)

        # Glowing thin vertical accent seam facing center
        seam_x = px + (0.215 if px < 0 else -0.215)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(seam_x, py - 0.12, -1.02 + ph * 0.45))
        seam = bpy.context.active_object
        seam.name = f"PillarGlowSeam_{i+1}"
        seam.scale = (0.022, 0.022, ph * 0.72)
        seam.data.materials.append(strip_mat)


def build_floating_embers(total_frames):
    ember_mat = bpy.data.materials.new("WarmEmberMat")
    ember_mat.use_nodes = True
    bsdf = ember_mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf_input(bsdf, "Base Color", (1.0, 0.55, 0.22, 1.0))
    set_bsdf_input(bsdf, "Emission Color", (1.0, 0.45, 0.16, 1.0))
    set_bsdf_input(bsdf, "Emission Strength", 12.0)

    rng = random.Random(2026)
    embers = []
    for i in range(44):
        ex = rng.uniform(-2.6, 2.6)
        ey = rng.uniform(-1.8, 5.5)
        ez = rng.uniform(-0.85, 2.6)
        rad = rng.uniform(0.010, 0.024)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad, location=(ex, ey, ez))
        obj = bpy.context.active_object
        obj.name = f"Ember_{i+1}"
        obj.data.materials.append(ember_mat)
        embers.append((obj, ex, ey, ez, rng.uniform(0.6, 1.5), rng.uniform(0, 6.28)))

    for f_idx, t_norm in [(1, 0.0), (max(2, total_frames // 2), 0.5), (total_frames, 1.0)]:
        for obj, ex, ey, ez, spd, phase in embers:
            obj.location.x = ex + 0.14 * math.sin(t_norm * math.pi * 2.0 * spd + phase)
            obj.location.z = ez + t_norm * 0.42 * spd
            obj.keyframe_insert(data_path="location", frame=f_idx)


def setup_world_volumetrics():
    world = bpy.data.worlds.new("VynoxMidnightWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.008, 0.006, 0.014, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.58, 0.28, 0.34, 1.0)
    vol.inputs["Density"].default_value = 0.011
    vol.inputs["Anisotropy"].default_value = 0.68

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])


def setup_lighting_and_camera(total_frames):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.12))
    target = bpy.context.active_object
    target.name = "HeroFocusTarget"

    # Volumetric Halo Rim Backlight (angled cleanly to frame center-lower hero, keeping upper sky dark)
    bpy.ops.object.light_add(type="SPOT", location=(0.0, 5.0, 1.8))
    spot_back = bpy.context.active_object
    spot_back.name = "CrimsonVolumetricBackSpot"
    spot_back.data.energy = 1900.0
    spot_back.data.color = (1.0, 0.22, 0.26)
    spot_back.data.spot_size = math.radians(44)
    spot_back.data.spot_blend = 0.65
    spot_back.data.shadow_soft_size = 0.35
    trk = spot_back.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Overhead Warm Gold Key Spotlight
    bpy.ops.object.light_add(type="SPOT", location=(-2.0, -1.8, 3.6))
    spot_key = bpy.context.active_object
    spot_key.name = "GoldCinemaKeySpot"
    spot_key.data.energy = 1250.0
    spot_key.data.color = (1.0, 0.78, 0.48)
    spot_key.data.spot_size = math.radians(52)
    spot_key.data.spot_blend = 0.7
    spot_key.data.shadow_soft_size = 0.55
    trk2 = spot_key.constraints.new("TRACK_TO")
    trk2.target = target
    trk2.track_axis = "TRACK_NEGATIVE_Z"
    trk2.up_axis = "UP_Y"

    # Cool Blue Fill Area Light
    bpy.ops.object.light_add(type="AREA", location=(3.0, -2.4, 0.8))
    fill = bpy.context.active_object
    fill.name = "MidnightBlueFill"
    fill.data.energy = 160.0
    fill.data.color = (0.38, 0.58, 1.0)
    fill.data.size = 2.4
    trk3 = fill.constraints.new("TRACK_TO")
    trk3.target = target
    trk3.track_axis = "TRACK_NEGATIVE_Z"
    trk3.up_axis = "UP_Y"

    # 50mm Vertical Cinema Camera pulled back so full hero + pedestal frame in lower 65%
    bpy.ops.object.camera_add(location=(0.65, -5.85, 0.62))
    cam = bpy.context.active_object
    cam.name = "CinemaCamera50mm"
    cam.data.lens = 48.0
    cam.data.sensor_width = 36.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 2.0

    cam_trk = cam.constraints.new("TRACK_TO")
    cam_trk.target = target
    cam_trk.track_axis = "TRACK_NEGATIVE_Z"
    cam_trk.up_axis = "UP_Y"
    bpy.context.scene.camera = cam

    for f in range(1, total_frames + 1, max(1, total_frames // 20)):
        p = (f - 1) / max(1, total_frames - 1)
        ease = 0.5 - 0.5 * math.cos(math.pi * p)
        cam.location = (
            0.65 - 1.25 * ease,
            -5.85 + 1.05 * ease,
            0.62 + 0.16 * math.sin(p * math.pi),
        )
        cam.keyframe_insert(data_path="location", frame=f)
    cam.location = (-0.60, -4.80, 0.62)
    cam.keyframe_insert(data_path="location", frame=total_frames)
    return target


def setup_sculta_hero(glb_path: str, total_frames: int):
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imported = [o for o in bpy.context.selected_objects]
    if not imported:
        raise RuntimeError(f"No objects imported from {glb_path}")

    # Scale hero cleanly and place slightly below vertical center (leaves top 35% clean for subtitles)
    hero_root = bpy.data.objects.new("ScultaHeroRoot", None)
    bpy.context.scene.collection.objects.link(hero_root)
    hero_root.location = (0.0, 0.0, -0.32)

    ring_objs = {}
    core_objs = []
    for obj in imported:
        if obj.parent is None:
            obj.parent = hero_root
        low = obj.name.lower()
        if obj.type == "MESH":
            for k in ("ring_outer", "ring_mid", "ring_inner"):
                if k in low:
                    ring_objs[k] = obj
            if "core_" in low:
                core_objs.append(obj)
            # Upgrade Sculta GLB material emission slightly so Fog Glow pops in Blender
            for m in obj.data.materials:
                if m and m.use_nodes:
                    bsdf = m.node_tree.nodes.get("Principled BSDF")
                    if bsdf:
                        if "crimson_metal" in m.name:
                            set_bsdf_input(bsdf, "Emission Strength", 1.8)
                        elif "core" in m.name:
                            set_bsdf_input(bsdf, "Emission Strength", 5.5)

    # Animate independent gimbal ring rotation + gentle levitating core
    spin_rates = {
        "ring_outer": (0.15, 0.0, 0.85),
        "ring_mid": (0.75, 0.35, -0.55),
        "ring_inner": (-0.45, 1.05, 0.30),
    }
    for name, obj in ring_objs.items():
        base_rot = tuple(obj.rotation_euler)
        rx_s, ry_s, rz_s = spin_rates[name]
        for f in (1, total_frames):
            p = (f - 1) / max(1, total_frames - 1)
            ang = p * math.pi * 2.0
            obj.rotation_euler = (
                base_rot[0] + rx_s * ang * 0.5,
                base_rot[1] + ry_s * ang * 0.5,
                base_rot[2] + rz_s * ang * 0.5,
            )
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    for obj in core_objs:
        bz = obj.location.z
        for idx, f in enumerate((1, max(2, total_frames // 2), total_frames)):
            obj.location.z = bz + (0.06 if idx == 1 else 0.0)
            obj.keyframe_insert(data_path="location", frame=f)


def setup_compositor(scene):
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 0.78
    glare.size = 7
    glare.mix = -0.35

    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = -0.012
    lens.inputs["Dispersion"].default_value = 0.014

    comp = nt.nodes.new("CompositorNodeComposite")

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], lens.inputs["Image"])
    nt.links.new(lens.outputs["Image"], comp.inputs["Image"])


def main():
    argv = sys.argv
    cfg_path = argv[argv.index("--") + 1]
    cfg = json.loads(Path(cfg_path).read_text())

    clear_scene()
    scene = bpy.context.scene
    fps = int(cfg.get("fps", 30))
    duration = float(cfg.get("duration", 4.0))
    total_frames = max(1, int(round(fps * duration)))
    w = int(cfg.get("width", 1080))
    h = int(cfg.get("height", 1920))
    single_frame = cfg.get("single_frame")

    scene.render.engine = cfg.get("engine", "BLENDER_EEVEE_NEXT")
    if scene.render.engine == "BLENDER_EEVEE_NEXT":
        scene.eevee.taa_render_samples = int(cfg.get("samples", 24))
        scene.eevee.use_raytracing = True
        scene.eevee.use_volumetric_shadows = True
        scene.eevee.volumetric_tile_size = "4"
    else:
        scene.cycles.samples = int(cfg.get("samples", 24))
        scene.cycles.use_denoising = True

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    setup_world_volumetrics()
    build_wet_obsidian_floor(scene.collection)
    build_monolith_colonnade()
    build_floating_embers(total_frames)
    setup_sculta_hero(cfg["glb_path"], total_frames)
    setup_lighting_and_camera(total_frames)
    setup_compositor(scene)

    blend_out = cfg.get("blend_out")
    if blend_out:
        Path(blend_out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    if single_frame:
        scene.frame_set(int(single_frame))
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(cfg["out_path"])
        bpy.ops.render.render(write_still=True)
    else:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.filepath = str(cfg["out_path"])
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
'''


def render_blender_cinema(
    glb_path: str | Path,
    out_path: str | Path,
    blend_out: str | Path | None = None,
    duration: float = 4.2,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    samples: int = 20,
    single_frame: int | None = None,
    blender_bin: str | Path = DEFAULT_BLENDER_BIN,
) -> Path:
    import tempfile

    glb_abs = Path(glb_path).resolve()
    out_abs = Path(out_path).resolve()
    out_abs.parent.mkdir(parents=True, exist_ok=True)

    cfg = {
        "glb_path": str(glb_abs),
        "out_path": str(out_abs),
        "blend_out": str(Path(blend_out).resolve()) if blend_out else None,
        "duration": duration,
        "fps": fps,
        "width": width,
        "height": height,
        "samples": samples,
        "single_frame": single_frame,
        "engine": "BLENDER_EEVEE_NEXT",
    }

    with tempfile.TemporaryDirectory() as td:
        worker_py = Path(td) / "worker.py"
        cfg_json = Path(td) / "cfg.json"
        worker_py.write_text(BLENDER_WORKER_SCRIPT, encoding="utf-8")
        cfg_json.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        subprocess.run(
            [str(blender_bin), "-b", "--python-exit-code", "1", "--python", str(worker_py), "--", str(cfg_json)],
            check=True,
        )
    return out_abs
