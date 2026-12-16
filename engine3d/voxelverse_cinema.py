#!/usr/bin/env python3
"""
VOXELVERSE — Blender 4.2.23 LTS Continuous 3D Music & Lyrics Cinema Engine
Adheres strictly to the VOXELVERSE Master Prompt:
  - 65% deep obsidian/charcoal, 20% brushed silver & liquid chrome,
    10% cold nocturnal slate atmosphere, 5% restrained solar-gold accent rim
  - Continuous 3-chamber 3D architectural trajectory (no slideshow cuts):
      Chamber 1: Infinite obsidian & brushed-titanium rib corridor
      Portal Pass-Through: Camera physically dollies through Sculta `voxelverse_portal.glb`
      Chamber 2/3: Reflective dark-chrome sanctuary + Sculta `voxelverse_monolith.glb`
  - Central 3D extruded & beveled typography (`Montserrat-Bold`) inside the 3D scene
  - Frame-by-frame audio-reactive FFT curves (bass, drums, vocals, highs)
"""

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

DEFAULT_BLENDER_BIN = Path("/home/pratik/.local/tools/blender/blender")


def extract_fft_curves(wav_path: str | Path, fps: int = 24, duration: float = 16.0) -> dict[str, list[float]]:
    """Extracts smoothed 4-band FFT curves (bass, drums, vocals, highs) at exact video frame rate."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        pcm = pcm.reshape(-1, nch).mean(axis=1)

    total_frames = int(round(fps * duration))
    hop = int(sr / fps)
    win = max(512, int(sr / 12))
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    hann = np.hanning(win).astype(np.float32)

    m_bass = (freqs >= 25) & (freqs <= 145)
    m_drum = (freqs > 145) & (freqs <= 900)
    m_vox = (freqs >= 350) & (freqs <= 3200)
    m_high = (freqs >= 4500) & (freqs <= 12000)

    raw = {"bass": [], "drums": [], "vocals": [], "highs": []}
    for f in range(total_frames):
        s = min(max(0, len(pcm) - win), f * hop)
        seg = pcm[s:s + win] * hann
        mag = np.abs(np.fft.rfft(seg))
        raw["bass"].append(float(np.mean(mag[m_bass])))
        raw["drums"].append(float(np.mean(mag[m_drum])))
        raw["vocals"].append(float(np.mean(mag[m_vox])))
        raw["highs"].append(float(np.mean(mag[m_high])))

    def norm_smooth(vals: list[float], attack: float = 0.72, decay: float = 0.78) -> list[float]:
        arr = np.array(vals, dtype=np.float32)
        p98 = max(1e-5, float(np.percentile(arr, 98)))
        arr = np.clip(arr / p98, 0.0, 1.0)
        out = np.zeros_like(arr)
        cur = 0.0
        for i, v in enumerate(arr):
            if v > cur:
                cur = cur + (v - cur) * attack
            else:
                cur = cur * decay + v * (1.0 - decay)
            out[i] = round(float(cur), 4)
        return out.tolist()

    # For drums, use transient flux (positive delta) so lighting accents punch cleanly on hits only
    d_arr = np.array(raw["drums"], dtype=np.float32)
    flux = np.maximum(0.0, np.diff(d_arr, prepend=d_arr[0]))
    return {
        "bass": norm_smooth(raw["bass"], attack=0.55, decay=0.82),
        "drums": norm_smooth(flux.tolist(), attack=0.92, decay=0.58),
        "vocals": norm_smooth(raw["vocals"], attack=0.68, decay=0.76),
        "highs": norm_smooth(raw["highs"], attack=0.50, decay=0.80),
    }


VOXELVERSE_WORKER = r'''
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def set_bsdf(bsdf, name, val):
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = val


def make_pbr_mat(name, base=(0.04, 0.04, 0.05, 1.0), metallic=0.8, roughness=0.25,
                 coat=0.0, transmission=0.0, ior=1.5, emissive=(0.0, 0.0, 0.0, 1.0), em_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, "Base Color", base)
    set_bsdf(bsdf, "Metallic", metallic)
    set_bsdf(bsdf, "Roughness", roughness)
    set_bsdf(bsdf, "Coat Weight", coat)
    set_bsdf(bsdf, "Transmission Weight", transmission)
    set_bsdf(bsdf, "IOR", ior)
    set_bsdf(bsdf, "Emission Color", emissive)
    set_bsdf(bsdf, "Emission Strength", em_strength)
    return mat


def build_wet_obsidian_corridor_floor():
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 26.0, -1.25))
    floor = bpy.context.active_object
    floor.name = "ObsidianReflectiveFloor"

    mat = bpy.data.materials.new("VoxelObsidianFloorMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (0.010, 0.011, 0.015, 1.0))
    set_bsdf(bsdf, "Metallic", 0.52)
    set_bsdf(bsdf, "Coat Weight", 0.72)
    set_bsdf(bsdf, "Coat Roughness", 0.03)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.025, 0.025, 0.025, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.015

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    floor.data.materials.append(mat)
    return floor


def build_architecture_and_monoliths(portal_glb: str, monolith_glb: str):
    # Materials adhering to 65% obsidian / 20% brushed chrome / 10% slate / 5% solar gold
    m_obsidian = make_pbr_mat("ObsidianRib", (0.018, 0.020, 0.026, 1.0), metallic=0.78, roughness=0.26, coat=0.25)
    m_silver = make_pbr_mat("BrushedSilverTrim", (0.76, 0.80, 0.86, 1.0), metallic=0.96, roughness=0.16)
    m_chrome = make_pbr_mat("LiquidChromeOrb", (0.90, 0.92, 0.96, 1.0), metallic=1.0, roughness=0.04)
    m_glass = make_pbr_mat("SmokedGlassSlab", (0.10, 0.12, 0.16, 1.0), metallic=0.05, roughness=0.05, transmission=0.84, ior=1.52)

    corridor_ribs = []
    # Chamber 1: Architectural Corridor (y = -2.0 .. 11.5)
    for idx, y_pos in enumerate([0.0, 2.8, 5.6, 8.4, 11.2]):
        for side in (-1.0, 1.0):
            x_pos = side * 2.35
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos, y_pos, 1.35))
            rib = bpy.context.active_object
            rib.name = f"CorridorRib_{idx}_{'L' if side < 0 else 'R'}"
            rib.scale = (0.34, 0.65, 5.2)
            bev = rib.modifiers.new("Bevel", "BEVEL")
            bev.width = 0.03
            bev.segments = 2
            rib.data.materials.append(m_obsidian)
            corridor_ribs.append(rib)

            # Subtle brushed silver edge spline (non-emissive so it catches rim light naturally)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos - side * 0.18, y_pos - 0.30, 1.25))
            trim = bpy.context.active_object
            trim.name = f"SilverEdge_{idx}_{'L' if side < 0 else 'R'}"
            trim.scale = (0.028, 0.035, 4.6)
            trim.data.materials.append(m_silver)

        # High overhead dark architectural beam tying the corridor together
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_pos, 4.05))
        beam = bpy.context.active_object
        beam.name = f"OverheadSpan_{idx}"
        beam.scale = (5.05, 0.42, 0.32)
        beam.data.materials.append(m_obsidian)

    # Portal Gate at y = 13.8 (Camera passes physically THROUGH it at beat transition!)
    bpy.ops.import_scene.gltf(filepath=portal_glb)
    portal_root = bpy.data.objects.new("PortalRoot", None)
    bpy.context.scene.collection.objects.link(portal_root)
    portal_root.location = (0.0, 13.8, -0.05)
    for o in bpy.context.selected_objects:
        if o.parent is None:
            o.parent = portal_root

    # Chamber 2 Sanctuary Archways + Suspended Smoked Glass + Liquid Chrome Spheres (y = 18..34)
    sanctuary_pillars = []
    for idx, y_pos in enumerate([19.5, 24.5, 29.5]):
        for side in (-1.0, 1.0):
            x_pos = side * 3.15
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos, y_pos, 1.9))
            pil = bpy.context.active_object
            pil.name = f"SanctuaryMonolith_{idx}_{'L' if side < 0 else 'R'}"
            pil.scale = (0.65, 0.95, 6.4)
            bev = pil.modifiers.new("Bevel", "BEVEL")
            bev.width = 0.04
            bev.segments = 2
            pil.data.materials.append(m_obsidian)
            sanctuary_pillars.append(pil)

            # Suspended smoked glass architectural shard beside monolith
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos - side * 0.95, y_pos - 0.6, 1.2 + (idx % 2) * 0.35))
            glass = bpy.context.active_object
            glass.name = f"GlassShard_{idx}_{'L' if side < 0 else 'R'}"
            glass.scale = (0.035, 0.72, 2.6)
            glass.rotation_euler = (0.0, side * 0.08, side * 0.14)
            glass.data.materials.append(m_glass)

    # Floating liquid chrome sculptural spheres flanking Chamber 2
    chrome_orbs = []
    for idx, (ox, oy, oz, rad) in enumerate([
        (-1.45, 22.8, 0.35, 0.24),
        (1.55, 25.4, 0.95, 0.28),
        (-1.70, 28.2, 1.15, 0.22),
        (1.35, 31.4, 0.55, 0.26),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=rad, location=(ox, oy, oz))
        orb = bpy.context.active_object
        orb.name = f"LiquidChromeOrb_{idx}"
        orb.data.materials.append(m_chrome)
        chrome_orbs.append((orb, oz))

    # Sculta Focal Sculpture centered below central lyric band in Chamber 2 Sanctuary (y = 27.6)
    bpy.ops.import_scene.gltf(filepath=monolith_glb)
    mono_root = bpy.data.objects.new("ScultaSanctuaryMonolith", None)
    bpy.context.scene.collection.objects.link(mono_root)
    mono_root.location = (0.0, 27.6, -0.05)
    mono_root.scale = (0.95, 0.95, 0.95)
    mono_rings = {}
    for o in bpy.context.selected_objects:
        if o.parent is None:
            o.parent = mono_root
        low = o.name.lower()
        for k in ("halo_outer", "halo_mid", "glass_ring", "core_slab", "solar_slit"):
            if k in low:
                mono_rings[k] = o

    return {
        "corridor_ribs": corridor_ribs,
        "sanctuary_pillars": sanctuary_pillars,
        "chrome_orbs": chrome_orbs,
        "mono_root": mono_root,
        "mono_rings": mono_rings,
    }


def setup_world_and_atmosphere():
    world = bpy.data.worlds.new("VoxelverseWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.005, 0.006, 0.010, 1.0)
    bg.inputs["Strength"].default_value = 0.70

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.48, 0.56, 0.68, 1.0)  # 10% cold steel slate mist
    vol.inputs["Density"].default_value = 0.0075
    vol.inputs["Anisotropy"].default_value = 0.68

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])


def build_atmospheric_particles():
    # Controlled subtle metallic dust fragments — NOT confetti explosions
    mat = make_pbr_mat("MetallicDustSpeck", (0.88, 0.90, 0.95, 1.0), metallic=0.9, roughness=0.1,
                       emissive=(0.95, 0.82, 0.62, 1.0), em_strength=2.2)
    rng = random.Random(404)
    particles = []
    for i in range(65):
        px = rng.uniform(-2.4, 2.4)
        py = rng.uniform(1.0, 32.0)
        pz = rng.uniform(-0.8, 2.6)
        rad = rng.uniform(0.006, 0.015)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad, location=(px, py, pz))
        p = bpy.context.active_object
        p.name = f"DustFragment_{i}"
        p.data.materials.append(mat)
        particles.append((p, px, py, pz, rng.uniform(0.5, 1.4), rng.uniform(0, 6.28)))
    return particles


def build_3d_lyric_installations(lyric_specs: list[dict], font_bold_path: str, font_italic_path: str):
    f_bold = bpy.data.fonts.load(font_bold_path)
    f_italic = bpy.data.fonts.load(font_italic_path)

    mat_silver_txt = make_pbr_mat(
        "Lyric3DSilver",
        base=(0.86, 0.89, 0.94, 1.0),
        metallic=0.92,
        roughness=0.16,
        coat=0.45,
        emissive=(0.85, 0.90, 0.98, 1.0),
        em_strength=0.38,
    )
    mat_gold_txt = make_pbr_mat(
        "Lyric3DSolarGold",
        base=(0.96, 0.78, 0.44, 1.0),
        metallic=0.95,
        roughness=0.14,
        coat=0.5,
        emissive=(1.0, 0.72, 0.32, 1.0),
        em_strength=0.52,
    )

    lyric_objs = []
    for i, sp in enumerate(lyric_specs):
        root = bpy.data.objects.new(f"LyricCluster_{i}", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = tuple(sp["pos"])

        # Top subtle italic setup phrase
        if sp.get("line1"):
            bpy.ops.object.text_add(location=(0.0, 0.0, sp.get("line1_z", 0.20)))
            t1 = bpy.context.active_object
            t1.name = f"LyricLine1_{i}"
            t1.rotation_euler = (math.radians(90), 0.0, 0.0)
            td1 = t1.data
            td1.body = sp["line1"]
            td1.font = f_italic if sp.get("italic_top", True) else f_bold
            td1.size = sp.get("size1", 0.105)
            td1.extrude = 0.012
            td1.bevel_depth = 0.0010
            td1.bevel_resolution = 1
            td1.align_x = "CENTER"
            td1.align_y = "CENTER"
            td1.space_character = 1.12
            t1.data.materials.append(mat_silver_txt)
            t1.parent = root

        # Hero 3D dimensional line (clean zero-artifact bevel)
        if sp.get("line2"):
            bpy.ops.object.text_add(location=(0.0, 0.0, sp.get("line2_z", 0.0)))
            t2 = bpy.context.active_object
            t2.name = f"LyricLine2_{i}"
            t2.rotation_euler = (math.radians(90), 0.0, 0.0)
            td2 = t2.data
            td2.body = sp["line2"]
            td2.font = f_bold
            td2.size = sp.get("size2", 0.145)
            td2.extrude = 0.024
            td2.bevel_depth = 0.0014
            td2.bevel_resolution = 2
            td2.align_x = "CENTER"
            td2.align_y = "CENTER"
            td2.space_character = 1.07
            t2.data.materials.append(mat_gold_txt if sp.get("accent_gold") else mat_silver_txt)
            t2.parent = root

        # Optional 3rd line for balanced 9:16 portrait stacking
        if sp.get("line3"):
            bpy.ops.object.text_add(location=(0.0, 0.0, sp.get("line3_z", -0.20)))
            t3 = bpy.context.active_object
            t3.name = f"LyricLine3_{i}"
            t3.rotation_euler = (math.radians(90), 0.0, 0.0)
            td3 = t3.data
            td3.body = sp["line3"]
            td3.font = f_bold
            td3.size = sp.get("size3", 0.145)
            td3.extrude = 0.024
            td3.bevel_depth = 0.0014
            td3.bevel_resolution = 2
            td3.align_x = "CENTER"
            td3.align_y = "CENTER"
            td3.space_character = 1.07
            t3.data.materials.append(mat_gold_txt if sp.get("accent_gold_3") else mat_silver_txt)
            t3.parent = root

        lyric_objs.append({"root": root, "spec": sp})
    return lyric_objs, mat_gold_txt, mat_silver_txt


def setup_camera_and_lighting():
    # Focus target travels ahead of camera inside the central corridor
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.55))
    cam_target = bpy.context.active_object
    cam_target.name = "CinemaCamTarget"

    bpy.ops.object.camera_add(location=(0.0, -3.8, 0.55))
    cam = bpy.context.active_object
    cam.name = "VoxelverseCamera"
    cam.data.lens = 42.0
    cam.data.sensor_width = 36.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = cam_target
    cam.data.dof.aperture_fstop = 2.4

    trk = cam.constraints.new("TRACK_TO")
    trk.target = cam_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    bpy.context.scene.camera = cam

    # Moving Cool Rim Key Spot (follows ahead of camera so every 3D lyric casts dramatic metallic speculars)
    bpy.ops.object.light_add(type="SPOT", location=(-1.4, 2.0, 2.8))
    key_spot = bpy.context.active_object
    key_spot.name = "SilverKeyFollowSpot"
    key_spot.data.energy = 850.0
    key_spot.data.color = (0.86, 0.92, 1.0)
    key_spot.data.spot_size = math.radians(58)
    key_spot.data.spot_blend = 0.72
    key_spot.data.shadow_soft_size = 0.45
    ks_trk = key_spot.constraints.new("TRACK_TO")
    ks_trk.target = cam_target
    ks_trk.track_axis = "TRACK_NEGATIVE_Z"
    ks_trk.up_axis = "UP_Y"

    # Dedicated 5% Solar-Amber Backlight in Chamber 2 (angled slightly lower so central 3D lyrics sit cleanly over dark mist)
    bpy.ops.object.light_add(type="SPOT", location=(0.0, 31.5, 1.85))
    solar_spot = bpy.context.active_object
    solar_spot.name = "SolarAmberVolumetricSpot"
    solar_spot.data.energy = 3200.0
    solar_spot.data.color = (1.0, 0.72, 0.34)
    solar_spot.data.spot_size = math.radians(46)
    solar_spot.data.spot_blend = 0.65
    solar_spot.data.shadow_soft_size = 0.4

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 25.0, 0.35))
    solar_tgt = bpy.context.active_object
    solar_tgt.name = "SolarSpotTarget"
    ss_trk = solar_spot.constraints.new("TRACK_TO")
    ss_trk.target = solar_tgt
    ss_trk.track_axis = "TRACK_NEGATIVE_Z"
    ss_trk.up_axis = "UP_Y"

    # Subtle steel-blue overhead architectural wash along corridor & sanctuary
    bpy.ops.object.light_add(type="AREA", location=(1.8, 14.0, 3.2))
    portal_fill = bpy.context.active_object
    portal_fill.name = "PortalColdFill"
    portal_fill.data.energy = 320.0
    portal_fill.data.color = (0.62, 0.76, 0.96)
    portal_fill.data.size = 3.0

    # Dedicated front-rim chrome grazing light on Sculta Sanctuary Monolith so chrome rings gleam cleanly
    bpy.ops.object.light_add(type="AREA", location=(-2.4, 23.2, 1.4))
    chrome_sheen = bpy.context.active_object
    chrome_sheen.name = "SanctuaryChromeSheen"
    chrome_sheen.data.energy = 680.0
    chrome_sheen.data.color = (0.85, 0.90, 0.98)
    chrome_sheen.data.size = 2.6
    cs_trk = chrome_sheen.constraints.new("TRACK_TO")
    cs_trk.target = solar_tgt
    cs_trk.track_axis = "TRACK_NEGATIVE_Z"
    cs_trk.up_axis = "UP_Y"

    # Soft architectural rim wash in Chamber 1 corridor so flanking obsidian ribs read cleanly
    bpy.ops.object.light_add(type="AREA", location=(0.0, 4.5, 3.3))
    corridor_wash = bpy.context.active_object
    corridor_wash.name = "CorridorSilverWash"
    corridor_wash.data.energy = 420.0
    corridor_wash.data.color = (0.68, 0.78, 0.92)
    corridor_wash.data.size = 4.5

    return cam, cam_target, key_spot, solar_spot


def setup_compositor(scene):
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.35   # Strictly selective: only brightest highlights bloom
    glare.size = 6
    glare.mix = -0.45
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def apply_frame_state(frame_num: int, total_frames: int, fps: int, fft: dict, env: dict,
                      lyric_objs: list, cam, cam_target, key_spot, solar_spot, particles,
                      mat_gold_txt, mat_silver_txt):
    f_idx = max(0, min(len(fft["bass"]) - 1, frame_num - 1))
    t = (frame_num - 1) / fps
    p = (frame_num - 1) / max(1, total_frames - 1)

    bass = fft["bass"][f_idx]
    drums = fft["drums"][f_idx]
    vox = fft["vocals"][f_idx]
    highs = fft["highs"][f_idx]

    # Directed Cinema Camera (v2): focal breathing + low-angle hero tilt on drop
    cam.data.lens = 40.0 + 7.5 * math.sin(p * math.pi) + (3.5 * bass if t >= 11.0 else 0.0)
    cam.data.dof.aperture_fstop = 2.2
    drop_tilt = 0.12 * min(1.0, max(0.0, (t - 11.0) / 1.5))
    cam_y = -3.4 + 27.6 * (0.85 * p + 0.15 * (0.5 - 0.5 * math.cos(math.pi * p)))
    cam_x = 0.28 * math.sin(t * 0.42) - (0.35 * math.sin(max(0.0, t - 11.0) * 0.65) if t > 11.0 else 0.0)
    cam_z = 0.54 + 0.14 * math.sin(p * math.pi * 1.5) - 0.025 * bass - (0.06 * min(1.0, max(0.0, (t - 11.0) / 1.5)))
    cam.location = (cam_x, cam_y, cam_z)
    cam_target.location = (cam_x * 0.35, cam_y + 3.45, 0.58 + drop_tilt + 0.05 * math.sin(t * 0.5))

    key_spot.location = (cam_x - 1.35, cam_y + 1.2, 2.55)
    key_spot.data.energy = 780.0 + 950.0 * drums
    solar_spot.data.energy = (2400.0 + 3600.0 * drums + 2200.0 * bass) if t >= 5.5 else 1100.0

    # Bass modulates monumental corridor rib scale in a traveling architectural wave
    for i, rib in enumerate(env["corridor_ribs"]):
        wave = 0.65 + 0.35 * math.sin(t * 2.8 - i * 0.6)
        rib.scale.z = 5.15 + 0.65 * bass * wave
    for i, pil in enumerate(env["sanctuary_pillars"]):
        pil.scale.z = 6.3 + 0.75 * bass

    # Liquid chrome orbs gently drift with highs & bass
    for i, (orb, oz) in enumerate(env["chrome_orbs"]):
        orb.location.z = oz + 0.12 * math.sin(t * 0.9 + i) + 0.08 * bass

    # Sculta Sanctuary Monolith smooth precision gimbal rotation (speeds slightly on drop)
    mr = env["mono_rings"]
    drop_boost = 1.35 if t >= 11.0 else 1.0
    if "halo_outer" in mr:
        mr["halo_outer"].rotation_euler = (math.radians(74), math.radians(14) + t * 0.38 * drop_boost, t * 0.22)
    if "halo_mid" in mr:
        mr["halo_mid"].rotation_euler = (math.radians(-58) + t * 0.52 * drop_boost, math.radians(32), -t * 0.35)
    if "glass_ring" in mr:
        mr["glass_ring"].rotation_euler = (math.radians(18), math.radians(-22) + t * 0.28, t * 0.40)

    # Metallic dust particles drift upward faster on drum hits & shimmer on highs
    for i, (pt, px, py, pz, spd, ph) in enumerate(particles):
        pt.location = (
            px + 0.10 * math.sin(t * 0.8 * spd + ph),
            py,
            pz + ((t * 0.22 * spd + 0.35 * drums) % 2.4) * 0.4,
        )
        s = 1.0 + 0.65 * highs
        pt.scale = (s, s, s)

    # Active 3D Extruded Typography transforms — smooth emergence & vocal reactivity!
    for item in lyric_objs:
        root = item["root"]
        sp = item["spec"]
        s_t, e_t = sp["start"], sp["end"]
        bx, by, bz = sp["pos"]
        visible = (s_t - 0.08 <= t <= e_t + 0.14)
        root.hide_render = not visible
        root.hide_viewport = not visible
        for ch in root.children:
            ch.hide_render = not visible
            ch.hide_viewport = not visible
        if not visible:
            continue
        # Smooth staggered per-line cubic emergence (0.09s cascade) + soft retreat
        if t < s_t + 0.48:
            root.location = (bx, by, bz)
            sc = 1.0 + 0.025 * vox
            children_sorted = sorted(root.children, key=lambda o: o.location.z, reverse=True)
            for li, ch in enumerate(children_sorted):
                lu = max(0.0, min(1.0, (t - (s_t + li * 0.09)) / 0.30))
                lease = 1.0 - (1.0 - lu) ** 3
                ch.scale = (max(0.01, 0.82 + 0.18 * lease),) * 3
        elif t > e_t - 0.22:
            u = max(0.0, min(1.0, (t - (e_t - 0.22)) / 0.22))
            ease = u ** 2
            root.location = (bx, by - ease * 0.85, bz + ease * 0.15)
            sc = max(0.01, (1.0 - 0.25 * ease))
            for ch in root.children:
                ch.scale = (1.0, 1.0, 1.0)
        else:
            root.location = (bx, by, bz + 0.02 * math.sin(t * 2.2) + 0.018 * vox)
            sc = 1.0 + 0.03 * vox + (0.02 * bass if sp.get("heavy") else 0.0)
            for ch in root.children:
                ch.scale = (1.0, 1.0, 1.0)
        root.scale = (sc, sc, sc)

    # Subtle vocal edge warmth on 3D typography
    for m, base_em in ((mat_silver_txt, 0.48), (mat_gold_txt, 0.65)):
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = base_em + 0.38 * vox


def main():
    argv = sys.argv
    cfg = json.loads(Path(argv[argv.index("--") + 1]).read_text())

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    fps = int(cfg["fps"])
    duration = float(cfg["duration"])
    total_frames = int(round(fps * duration))

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = int(cfg.get("samples", 8))
    scene.eevee.use_raytracing = True
    scene.eevee.use_volumetric_shadows = True
    scene.eevee.volumetric_tile_size = "4"

    scene.render.resolution_x = int(cfg.get("width", 1080))
    scene.render.resolution_y = int(cfg.get("height", 1920))
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = int(cfg.get("frame_start", 1))
    scene.frame_end = total_frames
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    print("[VOXELVERSE] Setting up world + floor...", flush=True)
    setup_world_and_atmosphere()
    build_wet_obsidian_corridor_floor()
    print("[VOXELVERSE] Importing Sculta GLBs + architecture...", flush=True)
    env = build_architecture_and_monoliths(cfg["portal_glb"], cfg["monolith_glb"])
    print("[VOXELVERSE] Creating subtle dust particles + 3D extruded typography...", flush=True)
    particles = build_atmospheric_particles()
    lyric_objs, mat_gold_txt, mat_silver_txt = build_3d_lyric_installations(
        cfg["lyrics"], cfg["font_bold"], cfg["font_italic"]
    )
    print("[VOXELVERSE] Setting up camera, lighting & compositor...", flush=True)
    cam, cam_target, key_spot, solar_spot = setup_camera_and_lighting()
    setup_compositor(scene)

    fft = cfg["fft"]
    def on_frame(scn):
        apply_frame_state(
            scn.frame_current, total_frames, fps, fft, env, lyric_objs,
            cam, cam_target, key_spot, solar_spot, particles,
            mat_gold_txt, mat_silver_txt
        )

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)

    # Save inspectable `.blend` at representative climax frame
    if cfg.get("blend_out"):
        print("[VOXELVERSE] Saving .blend...", flush=True)
        scene.frame_set(min(total_frames, 230))
        Path(cfg["blend_out"]).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(cfg["blend_out"]))

    sample_frames = cfg.get("sample_frames")
    if sample_frames:
        out_dir = Path(cfg["frames_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "PNG"
        for f_num in sample_frames:
            print(f"[VOXELVERSE] Rendering sample frame {f_num}...", flush=True)
            scene.frame_set(int(f_num))
            scene.render.filepath = str(out_dir / f"sample_{int(f_num):04d}.png")
            bpy.ops.render.render(write_still=True)
        return

    frames_dir = Path(cfg["frames_dir"])
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    for f_num in range(1, total_frames + 1):
        out_png = frames_dir / f"frame_{f_num:04d}.png"
        if out_png.exists() and out_png.stat().st_size > 10_000:
            continue
        scene.frame_set(f_num)
        on_frame(scene)
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
'''


def run_voxelverse_blender(cfg: dict, blender_bin: Path = DEFAULT_BLENDER_BIN) -> None:
    import os
    with tempfile.TemporaryDirectory() as td:
        worker_py = Path(td) / "voxelverse_worker.py"
        cfg_json = Path(td) / "cfg.json"
        b_env_dir = Path(td) / "b_xdg"
        b_env_dir.mkdir(parents=True, exist_ok=True)
        worker_py.write_text(VOXELVERSE_WORKER, encoding="utf-8")
        cfg_json.write_text(json.dumps(cfg), encoding="utf-8")
        env = dict(os.environ)
        env["XDG_RUNTIME_DIR"] = str(b_env_dir)
        env["DBUS_SESSION_BUS_ADDRESS"] = ""
        env["BLENDER_USER_CONFIG"] = str(b_env_dir / "cfg")
        env["BLENDER_USER_SCRIPTS"] = str(b_env_dir / "scripts")
        subprocess.run(
            [str(blender_bin), "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(worker_py), "--", str(cfg_json)],
            check=True,
            env=env,
        )
