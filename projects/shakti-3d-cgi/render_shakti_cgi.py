"""SHAKTI – THE LAST DEFENDER (Part 1) | Full 3D Skeletal CGI Film Renderer (Blender 4.2 EEVEE Next).

4 Real 3D Animated Scenes (20.0s @ 24fps = 480 frames, zero static photo slides):
  Scene 1 (1..120):   Neo-Bharat 2099 skyline, flying ships, blackout + Obsidian TITAN stomping forward.
  Scene 2 (121..240): Underground glowing crystal chamber + Aarav full-body walking toward the pedestal.
  Scene 3 (241..360): Crystal surge, cobalt-titanium armor & sapphire V-eyes + chest reactor awakening.
  Scene 4 (361..480): Shakti full-body sprinting across wet neon street toward TITAN in distant fog.

Run preview keyframes first:
  DISPLAY=:0 ~/.local/tools/blender/blender -b --python-exit-code 1 -P projects/shakti-3d-cgi/render_shakti_cgi.py -- --preview
Run full 480-frame render:
  DISPLAY=:0 ~/.local/tools/blender/blender -b --python-exit-code 1 -P projects/shakti-3d-cgi/render_shakti_cgi.py -- --full
"""
import math
import random
import sys
from pathlib import Path
import bpy
import mathutils

ROOT = Path(__file__).resolve().parent
CHARS = ROOT / "assets" / "chars"
ENVS = ROOT / "assets" / "env"
FRAMES_DIR = ROOT / "frames"
VERIFY_DIR = ROOT / "verify"

FPS = 24
RES_X, RES_Y = 720, 1280
EEVEE_SAMPLES = 8


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render_and_compositor():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = RES_X
    sc.render.resolution_y = RES_Y
    sc.render.fps = FPS
    sc.eevee.taa_render_samples = EEVEE_SAMPLES
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "Medium High Contrast"

    # Compositor Fog Glow for real sci-fi eye/crystal/neon bloom
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 0.85
    glare.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    return sc


def make_mat(name, color, metallic=0.0, roughness=0.4, emission=None, em_strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_world(bg_rgb=(0.025, 0.048, 0.095), bg_strength=1.1):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
    bg.inputs["Strength"].default_value = bg_strength


def add_fog_box(center=(0, 20, 12), size=(40, 90, 35), density=0.008):
    """Finite atmospheric haze box (does NOT block distant SUN lights!)."""
    if density <= 0:
        return
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    box = bpy.context.active_object
    box.scale = size
    m = bpy.data.materials.new("LocalFog")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.16, 0.28, 0.45, 1.0)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.4
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box.data.materials.append(m)


def anchor_bone_no_scale(arm, bone_name):
    bpy.ops.object.empty_add(type="PLAIN_AXES")
    anc = bpy.context.active_object
    cl = anc.constraints.new("COPY_LOCATION")
    cl.target = arm
    cl.subtarget = bone_name
    cr = anc.constraints.new("COPY_ROTATION")
    cr.target = arm
    cr.subtarget = bone_name
    return anc


def loop_action_nla(arm, action_name, start_frame, end_frame, speed=1.0, reverse=False):
    act = bpy.data.actions[action_name]
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = None
    track = arm.animation_data.nla_tracks.new()
    strip = track.strips.new(action_name, int(start_frame), act)
    strip.frame_start = start_frame
    strip.frame_end = end_frame
    strip.scale = 1.0 / speed
    strip.use_reverse = reverse
    dur = max(act.frame_range[1] - act.frame_range[0], 1.0)
    strip.repeat = ((end_frame - start_frame) * speed) / dur + 0.5
    return strip


def load_xbot_hero(mode="awakened", action_name="walk_Armature", start_f=1, end_f=120, speed=1.0):
    """Import Xbot rigged humanoid and style either as pre-suit tactical Aarav or awakened Shakti."""
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(CHARS / "Xbot.glb"))
    objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.rotation_mode = "XYZ"

    for o in objs:
        if o.type == "MESH":
            if "Icosphere" in o.name:
                o.hide_render = True
                continue
            for slot in o.material_slots:
                m = slot.material
                if not m:
                    continue
                m.use_nodes = True
                nt = m.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                if "Joints" in m.name:
                    bsdf.inputs["Base Color"].default_value = (0.014, 0.018, 0.03, 1.0)
                    bsdf.inputs["Metallic"].default_value = 0.65
                    bsdf.inputs["Roughness"].default_value = 0.42
                else:
                    if mode == "stealth":
                        # Pre-crystal tactical slate-navy jacket & armor
                        bsdf.inputs["Base Color"].default_value = (0.09, 0.14, 0.24, 1.0)
                        bsdf.inputs["Metallic"].default_value = 0.35
                        bsdf.inputs["Roughness"].default_value = 0.40
                    else:
                        # Awakened Shakti cobalt navy titanium superhero armor
                        bsdf.inputs["Base Color"].default_value = (0.045, 0.20, 0.65, 1.0)
                        bsdf.inputs["Metallic"].default_value = 0.86
                        bsdf.inputs["Roughness"].default_value = 0.22
                        bsdf.inputs["Coat Weight"].default_value = 0.75

    # Set temporary pose at start frame to locate exact chest/head surface for core & glowing V-eyes
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions["idle_Armature"]
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    if mode != "stealth":
        sp_anc = anchor_bone_no_scale(arm, "mixamorig:Spine2")
        hd_anc = anchor_bone_no_scale(arm, "mixamorig:Head")
        lh_anc = anchor_bone_no_scale(arm, "mixamorig:LeftHand")
        rh_anc = anchor_bone_no_scale(arm, "mixamorig:RightHand")
        bpy.context.view_layer.update()

        deps = bpy.context.evaluated_depsgraph_get()
        surf = next(o for o in objs if o.name.startswith("Beta_Surface")).evaluated_get(deps)
        chest_pts = [(surf.matrix_world @ v.co) for v in surf.data.vertices if abs((surf.matrix_world @ v.co).z - 1.32) < 0.04]
        cx = sum(p.x for p in chest_pts) / len(chest_pts)
        front_y = min(p.y for p in chest_pts)
        head_pts = [(surf.matrix_world @ v.co) for v in surf.data.vertices if abs((surf.matrix_world @ v.co).z - 1.63) < 0.04]
        hx = sum(p.x for p in head_pts) / len(head_pts)
        head_front_y = min(p.y for p in head_pts)

        cyan_glow = make_mat("ShaktiCyanGlow", (0.02, 0.85, 1.0), emission=(0.02, 0.88, 1.0), em_strength=10.0)
        dark_rim = make_mat("ShaktiRim", (0.015, 0.02, 0.04), metallic=0.95, roughness=0.2)

        # Chest reactor hexagon + dark bevel rim + chest point light
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.056, depth=0.016)
        rim = bpy.context.active_object
        rim.data.materials.append(dark_rim)
        rim.location = (cx, front_y - 0.001, 1.33)
        rim.rotation_euler = (math.radians(90), 0, 0)
        bpy.context.view_layer.update()
        rim.parent = sp_anc
        rim.matrix_parent_inverse = sp_anc.matrix_world.inverted()

        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.042, depth=0.022)
        core = bpy.context.active_object
        core.data.materials.append(cyan_glow)
        core.location = (cx, front_y - 0.004, 1.33)
        core.rotation_euler = (math.radians(90), 0, 0)
        bpy.context.view_layer.update()
        core.parent = sp_anc
        core.matrix_parent_inverse = sp_anc.matrix_world.inverted()

        # Fierce slanted sapphire V-eyes (+15 deg outer tilt)
        for sx in (-0.029, 0.029):
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            ey = bpy.context.active_object
            ey.data.materials.append(cyan_glow)
            ey.location = (hx + sx, head_front_y + 0.012, 1.635)
            ey.rotation_euler = (0, math.radians(15 if sx < 0 else -15), 0)
            ey.scale = (0.032, 0.018, 0.010)
            bpy.context.view_layer.update()
            ey.parent = hd_anc
            ey.matrix_parent_inverse = hd_anc.matrix_world.inverted()

        # Wrist gauntlet power emitters + hero chest point light
        for h_anc in (lh_anc, rh_anc):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032)
            orb = bpy.context.active_object
            orb.data.materials.append(cyan_glow)
            orb.parent = h_anc
            orb.location = (0, 0, 0)

        bpy.ops.object.light_add(type="POINT")
        hl = bpy.context.active_object
        hl.data.energy = 12.0
        hl.data.color = (0.05, 0.80, 1.0)
        hl.parent = sp_anc
        hl.location = (0, -0.25, 0)

    arm.animation_data.action = None
    loop_action_nla(arm, action_name, start_f, end_f, speed=speed)
    return arm


def load_titan_mech(action_name="Walk_RobotArmature", start_f=1, end_f=120, speed=0.85, scale_factor=2.4):
    """Import Mech_Stan, re-shade to obsidian gunmetal + fiery fierce red V-eyes & chest core."""
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(CHARS / "Mech_Stan.glb"))
    objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.rotation_mode = "XYZ"

    for o in objs:
        if o.type == "MESH":
            for slot in o.material_slots:
                m = slot.material
                if not m:
                    continue
                m.use_nodes = True
                nt = m.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                bsdf.inputs["Base Color"].default_value = (0.06, 0.068, 0.085, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.85
                bsdf.inputs["Roughness"].default_value = 0.34
                bsdf.inputs["Coat Weight"].default_value = 0.25

    if not arm.animation_data:
        arm.animation_data_create()
    arm.scale = (scale_factor, scale_factor, scale_factor)
    arm.animation_data.action = bpy.data.actions["Idle_RobotArmature"]
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    hd_anc = anchor_bone_no_scale(arm, "Head")
    ch_anc = anchor_bone_no_scale(arm, "Chest")
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()
    hpos = hd_anc.matrix_world.translation
    cpos = ch_anc.matrix_world.translation
    pts = [ev.matrix_world @ v.co for o in objs if o.type == "MESH" for ev in [o.evaluated_get(deps)] for v in ev.data.vertices]
    head_pts = [p for p in pts if p.z > hpos.z + 0.15 * scale_factor]
    hx = sum(p.x for p in head_pts) / len(head_pts)
    h_front_y = min(p.y for p in head_pts)
    chest_pts = [p for p in pts if abs(p.z - (cpos.z + 0.35 * scale_factor)) < 0.35 * scale_factor]
    cx = sum(p.x for p in chest_pts) / len(chest_pts)
    c_front_y = min(p.y for p in chest_pts)

    red_glow = make_mat("TitanRedGlow", (1.0, 0.008, 0.004), emission=(1.0, 0.015, 0.004), em_strength=7.5)

    # Fierce angry V-slanted crimson eyes (+18 deg inner scowl) scaled to match giant TITAN!
    for sx in (-0.34 * scale_factor, 0.34 * scale_factor):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        es = bpy.context.active_object
        es.data.materials.append(red_glow)
        es.location = (hx + sx, h_front_y - 0.04 * scale_factor, hpos.z + 0.27 * scale_factor)
        es.rotation_euler = (0, math.radians(18 if sx < 0 else -18), 0)
        es.scale = (0.32 * scale_factor, 0.12 * scale_factor, 0.11 * scale_factor)
        bpy.context.view_layer.update()
        es.parent = hd_anc
        es.matrix_parent_inverse = hd_anc.matrix_world.inverted()

    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.32 * scale_factor, depth=0.09 * scale_factor)
    cc = bpy.context.active_object
    cc.data.materials.append(red_glow)
    cc.location = (cx, c_front_y - 0.02 * scale_factor, cpos.z + 0.35 * scale_factor)
    cc.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    cc.parent = ch_anc
    cc.matrix_parent_inverse = ch_anc.matrix_world.inverted()

    # Red spotlight rim illuminating TITAN's face & chest plate
    bpy.ops.object.light_add(type="POINT")
    tl = bpy.context.active_object
    tl.data.energy = 1200.0
    tl.data.color = (1.0, 0.12, 0.06)
    tl.parent = ch_anc
    tl.location = (0, -3.5 * scale_factor, 0.8 * scale_factor)

    # Cool steel sky key light attached to TITAN (balanced so armor plates never clip white)
    bpy.ops.object.light_add(type="POINT")
    kl = bpy.context.active_object
    kl.data.energy = 420.0
    kl.data.color = (0.55, 0.78, 1.0)
    kl.parent = ch_anc
    kl.location = (2.8 * scale_factor, -4.2 * scale_factor, 3.2 * scale_factor)

    arm.animation_data.action = None
    loop_action_nla(arm, action_name, start_f, end_f, speed=speed)
    return arm


def build_cyber_city(start_f, end_f):
    """Build wet Neo-Bharat 2099 avenue, illuminated skyscrapers, neon sky-bridge, & animated hover-ships."""
    wet_road = make_mat("WetRoad", (0.015, 0.018, 0.025), metallic=0.3, roughness=0.12)
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 35, 0))
    bpy.context.active_object.data.materials.append(wet_road)

    # Glowing cyan street center strips
    neon_cyan = make_mat("NeonCyan", (0.05, 0.85, 1.0), emission=(0.05, 0.85, 1.0), em_strength=6.0)
    neon_amber = make_mat("NeonAmber", (1.0, 0.45, 0.1), emission=(1.0, 0.45, 0.1), em_strength=5.0)
    tower_mat = make_mat("DarkTower", (0.07, 0.09, 0.13), metallic=0.65, roughness=0.32)

    for yi in range(-10, 90, 8):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, yi, 0.02))
        st = bpy.context.active_object
        st.scale = (0.18, 4.5, 0.02)
        st.data.materials.append(neon_cyan)

    rng = random.Random(2099)
    # Left & Right cyber skyscrapers + illuminated strips
    for side in (-1, 1):
        for idx, y in enumerate(range(-12, 88, 11)):
            h = rng.uniform(22, 46)
            w = rng.uniform(6.5, 10.5)
            d = rng.uniform(7.5, 10.0)
            x = side * rng.uniform(10.5, 15.0)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2))
            b = bpy.context.active_object
            b.scale = (w, d, h)
            b.data.materials.append(tower_mat)

            # Neo-Bharat dome spire on alternate towers
            if idx % 2 == 0:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=w * 0.34, location=(x, y, h))
                dome = bpy.context.active_object
                dome.data.materials.append(tower_mat)

            # Glowing vertical cyan/amber architectural trims + window bands
            trim_m = neon_cyan if (idx + (1 if side > 0 else 0)) % 2 == 0 else neon_amber
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x - side * (w * 0.51), y, h * 0.52))
            strip = bpy.context.active_object
            strip.scale = (0.18, 0.45, h * 0.82)
            strip.data.materials.append(trim_m)

            for z_win in range(5, int(h - 3), 5):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x - side * (w * 0.51), y, z_win))
                win = bpy.context.active_object
                win.scale = (0.12, d * 0.72, 0.32)
                win.data.materials.append(trim_m)

    # Elevated sky-bridge crossing far down the avenue behind TITAN
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 52, 18.0))
    br = bpy.context.active_object
    br.scale = (26, 3.2, 1.1)
    br.data.materials.append(tower_mat)

    # Animated 3D Flying Hover-Ships (streaking smoothly over the street!)
    for i, (fname, x0, y0, z0, x1, y1, z1) in enumerate([
        ("Ship_Insurgent.glb", -14, 48, 18, 12, 8, 15),
        ("Ship_Executioner.glb", 14, 16, 22, -16, 56, 24),
        ("Ship_Insurgent.glb", -8, 60, 27, 10, 4, 20),
    ]):
        before = set(bpy.data.objects.keys())
        bpy.ops.import_scene.gltf(filepath=str(ENVS / fname))
        ships = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x0, y0, z0))
        root = bpy.context.active_object
        for s in ships:
            if s.parent is None:
                s.parent = root
        root.scale = (0.8, 0.8, 0.8)
        ang = math.atan2(y1 - y0, x1 - x0) - math.pi / 2
        root.rotation_euler = (math.radians(-6), math.radians(10 if i % 2 == 0 else -10), ang)
        root.location = (x0, y0, z0)
        root.keyframe_insert(data_path="location", frame=start_f)
        root.location = (x1, y1, z1)
        root.keyframe_insert(data_path="location", frame=end_f)

        # Glowing thruster light attached to each ship
        bpy.ops.object.light_add(type="POINT")
        sl = bpy.context.active_object
        sl.data.energy = 600
        sl.data.color = (0.1, 0.85, 1.0)
        sl.parent = root
        sl.location = (0, 0, 0)


def build_scene1(preview=False):
    """Scene 1 (1..120): Neo-Bharat 2099 flyover + blackout flash + TITAN stomping forward."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_world((0.022, 0.042, 0.088), bg_strength=1.2)
    add_fog_box(center=(0, 32, 18), size=(55, 110, 45), density=0.005)
    build_cyber_city(1, 120)

    # TITAN giant walking aggressively forward down the wet neon street!
    titan = load_titan_mech(action_name="Walk_RobotArmature", start_f=1, end_f=120, speed=0.95, scale_factor=2.3)
    titan.location = (0, 32.0, 0.0)
    titan.keyframe_insert(data_path="location", frame=1)
    titan.location = (0, 12.0, 0.0)
    titan.keyframe_insert(data_path="location", frame=120)

    # Overhead storm lightning key light that flashes dramatically around TITAN arrival
    bpy.ops.object.light_add(type="SUN", location=(8, -10, 30))
    sun = bpy.context.active_object
    sun.rotation_euler = (math.radians(42), math.radians(-18), math.radians(15))
    sun.data.energy = 2.8
    sun.data.color = (0.65, 0.82, 1.0)
    sun.data.keyframe_insert(data_path="energy", frame=1)
    sun.data.energy = 2.8
    sun.data.keyframe_insert(data_path="energy", frame=52)
    sun.data.energy = 11.0
    sun.data.keyframe_insert(data_path="energy", frame=56)
    sun.data.energy = 3.2
    sun.data.keyframe_insert(data_path="energy", frame=64)
    sun.data.energy = 9.5
    sun.data.keyframe_insert(data_path="energy", frame=90)
    sun.data.energy = 3.2
    sun.data.keyframe_insert(data_path="energy", frame=102)

    # Swooping aerial camera plunging down from city skyline to low-angle TITAN stomp!
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 30, 14))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=1)
    target.location = (0, 18, 9.5)
    target.keyframe_insert(data_path="location", frame=120)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 26
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (-3.5, 4.0, 21.0)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (2.6, 2.0, 6.2)
    cam.keyframe_insert(data_path="location", frame=65)
    cam.location = (-1.6, -2.5, 3.0)
    cam.keyframe_insert(data_path="location", frame=120)

    if preview:
        sc.frame_set(88)
        sc.render.filepath = str(VERIFY_DIR / "preview_s1_titan.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 1
        sc.frame_end = 120
        sc.render.filepath = str(FRAMES_DIR / "s1_")
        bpy.ops.render.render(animation=True)


def build_underground_chamber():
    """Build 3D ancient tech chamber, glowing cyan columns, stepped pedestal, & spinning blue crystal."""
    floor_m = make_mat("WetMetalFloor", (0.015, 0.02, 0.028), metallic=0.82, roughness=0.14)
    pillar_m = make_mat("StoneTechPillar", (0.03, 0.035, 0.045), metallic=0.45, roughness=0.55)
    rune_m = make_mat("CyanRune", (0.05, 0.85, 1.0), emission=(0.05, 0.88, 1.0), em_strength=7.0)
    crystal_m = make_mat("ShaktiCrystal", (0.15, 0.92, 1.0), metallic=0.1, roughness=0.06, emission=(0.08, 0.88, 1.0), em_strength=14.0)

    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(floor_m)
    # Ceiling overhead so chamber feels completely enclosed underground
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 8.0))
    bpy.context.active_object.rotation_euler = (math.pi, 0, 0)
    bpy.context.active_object.data.materials.append(pillar_m)

    # Pillars & glowing vertical rune strips framing the walk path
    for sx in (-3.2, 3.2):
        for py in (-2.0, 2.2, 6.4):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.55, depth=8.0, location=(sx, py, 4.0))
            p = bpy.context.active_object
            p.data.materials.append(pillar_m)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(sx - (0.52 if sx > 0 else -0.52), py, 3.2))
            r = bpy.context.active_object
            r.scale = (0.08, 0.14, 4.8)
            r.data.materials.append(rune_m)

    # Stepped metallic pedestal at y = 4.2
    for idx, (rad, h, z) in enumerate([(1.35, 0.25, 0.125), (0.95, 0.30, 0.40), (0.58, 0.65, 0.88)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rad, depth=h, location=(0, 4.2, z))
        st = bpy.context.active_object
        st.data.materials.append(pillar_m if idx != 1 else floor_m)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.04, location=(0, 4.2, 1.22))
    bpy.context.active_object.data.materials.append(rune_m)

    # Levitating faceted glowing crystal (animated bobbing & spinning!)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.45, location=(0, 4.2, 2.05))
    crys = bpy.context.active_object
    crys.scale = (0.52, 0.52, 1.35)
    crys.data.materials.append(crystal_m)
    crys.location = (0, 4.2, 2.0)
    crys.rotation_euler = (0, 0, 0)
    crys.keyframe_insert(data_path="location", frame=121)
    crys.keyframe_insert(data_path="rotation_euler", frame=121)
    crys.location = (0, 4.2, 2.22)
    crys.rotation_euler = (0, 0, math.pi * 2)
    crys.keyframe_insert(data_path="location", frame=240)
    crys.keyframe_insert(data_path="rotation_euler", frame=240)

    # Bright cyan crystal point light illuminating the whole cavern
    bpy.ops.object.light_add(type="POINT", location=(0, 4.2, 2.15))
    cl = bpy.context.active_object
    cl.data.energy = 360.0
    cl.data.color = (0.1, 0.85, 1.0)
    return cl, crys


def build_scene2(preview=False):
    """Scene 2 (121..240): Aarav walks full-body down the underground chamber toward the glowing crystal."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_world((0.015, 0.025, 0.045), bg_strength=1.0)
    build_underground_chamber()

    # Crisp 3-point hero fill & rim lighting so Aarav's walking silhouette & outfit are crisp
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -2.5, 2.6))
    l1 = bpy.context.active_object
    l1.data.energy = 420.0
    l1.data.size = 2.5
    l1.data.color = (0.65, 0.82, 1.0)
    bpy.ops.object.light_add(type="AREA", location=(2.2, 1.0, 2.8))
    l2 = bpy.context.active_object
    l2.data.energy = 320.0
    l2.data.size = 2.5
    l2.data.color = (0.15, 0.78, 1.0)

    # Aarav in stealth dark outfit walking cleanly toward crystal at y=4.2!
    # In Mixamo walk_Armature, Xbot faces -Y (Wait: let's rotate Z=180 deg so Xbot walks toward +Y!)
    aarav = load_xbot_hero(mode="stealth", action_name="walk_Armature", start_f=121, end_f=220, speed=1.0)
    aarav.rotation_euler = (0, 0, math.pi)
    aarav.location = (0.0, -1.2, 0.0)
    aarav.keyframe_insert(data_path="location", frame=121)
    aarav.location = (0.0, 2.2, 0.0)
    aarav.keyframe_insert(data_path="location", frame=220)
    aarav.location = (0.0, 2.2, 0.0)
    aarav.keyframe_insert(data_path="location", frame=240)
    loop_action_nla(aarav, "idle_Armature", 220, 240, speed=1.0)

    # Tracking side-three-quarter camera moving alongside Aarav as he walks toward the glowing pedestal
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.2, 1.3))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=121)
    target.location = (0, 3.6, 1.75)
    target.keyframe_insert(data_path="location", frame=240)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 28
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (-2.1, -2.5, 1.45)
    cam.keyframe_insert(data_path="location", frame=121)
    cam.location = (-1.9, 0.9, 1.55)
    cam.keyframe_insert(data_path="location", frame=240)

    if preview:
        sc.frame_set(180)
        sc.render.filepath = str(VERIFY_DIR / "preview_s2_walk.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 121
        sc.frame_end = 240
        sc.render.filepath = str(FRAMES_DIR / "s2_")
        bpy.ops.render.render(animation=True)


def build_scene3(preview=False):
    """Scene 3 (241..360): Hero awakening — Shakti strides powerfully forward as energy rings erupt!"""
    clear_scene()
    sc = setup_render_and_compositor()
    make_world((0.015, 0.028, 0.055), bg_strength=1.1)
    cl, _ = build_underground_chamber()
    cl.data.energy = 650.0

    # Horizontal plasma shockwave ring exploding outward along the wet chamber floor
    ring_m = make_mat("ShockwaveCyan", (0.05, 0.90, 1.0), emission=(0.05, 0.90, 1.0), em_strength=10.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.03, location=(0, 2.2, 0.08))
    ring = bpy.context.active_object
    ring.data.materials.append(ring_m)
    ring.scale = (0.3, 0.3, 0.3)
    ring.keyframe_insert(data_path="scale", frame=241)
    ring.scale = (7.5, 7.5, 0.4)
    ring.keyframe_insert(data_path="scale", frame=300)
    ring.scale = (14.0, 14.0, 0.05)
    ring.keyframe_insert(data_path="scale", frame=360)

    # Awakened Shakti striding powerfully toward camera (-Y!) with glowing chest core & V-eyes!
    shakti = load_xbot_hero(mode="awakened", action_name="walk_Armature", start_f=241, end_f=360, speed=1.1)
    shakti.location = (0, 2.4, 0)
    shakti.keyframe_insert(data_path="location", frame=241)
    shakti.location = (0, -0.4, 0)
    shakti.keyframe_insert(data_path="location", frame=360)

    # Strong front-key & back-rim studio lighting so cobalt titanium armor gleams!
    bpy.ops.object.light_add(type="AREA", location=(1.8, -3.2, 2.4))
    fk = bpy.context.active_object
    fk.data.energy = 550.0
    fk.data.size = 2.5
    fk.data.color = (0.75, 0.90, 1.0)
    bpy.ops.object.light_add(type="AREA", location=(-2.0, 2.5, 2.8))
    br = bpy.context.active_object
    br.data.energy = 500.0
    br.data.color = (0.1, 0.85, 1.0)

    # Heroic low-angle orbiting camera looking up at awakened Shakti
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 2.2, 1.15))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=241)
    target.location = (0, -0.4, 1.25)
    target.keyframe_insert(data_path="location", frame=360)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 30
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (1.5, -0.3, 0.75)
    cam.keyframe_insert(data_path="location", frame=241)
    cam.location = (-1.1, -2.5, 1.05)
    cam.keyframe_insert(data_path="location", frame=360)

    if preview:
        sc.frame_set(300)
        sc.render.filepath = str(VERIFY_DIR / "preview_s3_awakening.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 241
        sc.frame_end = 360
        sc.render.filepath = str(FRAMES_DIR / "s3_")
        bpy.ops.render.render(animation=True)


def build_scene4(preview=False):
    """Scene 4 (361..480): Shakti sprints full-body across the wet neon street toward colossal TITAN."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_world((0.022, 0.042, 0.088), bg_strength=1.2)
    add_fog_box(center=(0, 24, 15), size=(55, 110, 45), density=0.005)
    build_cyber_city(361, 480)

    # Storm lighting + tracking hero key light
    bpy.ops.object.light_add(type="SUN", location=(6, -12, 24))
    sun = bpy.context.active_object
    sun.rotation_euler = (math.radians(40), math.radians(-18), math.radians(15))
    sun.data.energy = 3.0
    sun.data.color = (0.65, 0.85, 1.0)

    # Shakti running full speed toward TITAN (+Y -> rotation Z = 180 deg)
    shakti = load_xbot_hero(mode="awakened", action_name="run_Armature", start_f=361, end_f=480, speed=1.15)
    shakti.rotation_euler = (0, 0, math.pi)
    shakti.location = (0, 0.0, 0.0)
    shakti.keyframe_insert(data_path="location", frame=361)
    shakti.location = (0, 14.5, 0.0)
    shakti.keyframe_insert(data_path="location", frame=480)

    # Attach bright key light moving with Shakti so his cobalt armor shines while sprinting!
    bpy.ops.object.light_add(type="POINT")
    hl = bpy.context.active_object
    hl.data.energy = 380.0
    hl.data.color = (0.65, 0.88, 1.0)
    hl.parent = shakti
    hl.location = (180, 220, 220)  # remember shakti armature scale = 0.01

    # TITAN looming down the avenue throwing heavy punches (`Punch_RobotArmature`)!
    titan = load_titan_mech(action_name="Punch_RobotArmature", start_f=361, end_f=480, speed=0.85, scale_factor=2.5)
    titan.location = (0, 32.0, 0.0)

    # Dynamic low-angle tracking dolly in front & side of sprinting Shakti with TITAN towering behind!
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 3.0, 1.4))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=361)
    target.location = (0, 19.0, 2.8)
    target.keyframe_insert(data_path="location", frame=480)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 24
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (-1.6, -2.4, 0.95)
    cam.keyframe_insert(data_path="location", frame=361)
    cam.location = (1.5, 11.8, 0.85)
    cam.keyframe_insert(data_path="location", frame=480)

    if preview:
        sc.frame_set(420)
        sc.render.filepath = str(VERIFY_DIR / "preview_s4_sprint.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 361
        sc.frame_end = 480
        sc.render.filepath = str(FRAMES_DIR / "s4_")
        bpy.ops.render.render(animation=True)


def main():
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["--preview"]
    mode = args[0] if args else "--preview"
    is_prev = mode == "--preview"
    build_scene1(preview=is_prev)
    build_scene2(preview=is_prev)
    build_scene3(preview=is_prev)
    build_scene4(preview=is_prev)
    print(f"RENDER_MODE={mode}_COMPLETE")


if __name__ == "__main__":
    main()
