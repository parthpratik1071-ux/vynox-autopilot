"""Blender 4.2 EEVEE Next Real-Life HDRI + Human Skeletal 3D Lyric Video Studio.

Renders 22.0s @ 24fps = 528 frames across 3 real-world-lit 3D cinema scenes:
  Scene 1 (1..218):   Midnight wet boulevard with real Shanghai Bund HDRI skyline, streetlights,
                      steel guardrails, parked Ferrari, and human hero walking (`M_Walk_001.glb`).
  Scene 2 (219..360): Neo-noir sci-fi corridor (`hallway.glb` floor-leveled) with hero striding on bass drop.
  Scene 3 (361..528): Rain-drenched night boulevard sprint (`M_Run_001.glb`) with Ferrari headlights behind hero.

Preview keyframes first:
  DISPLAY=:0 ~/.local/tools/blender/blender -b --python-exit-code 1 -P engine3d/blender_lyric_studio/render_lyric_3d.py -- --preview
Full 528-frame batch:
  DISPLAY=:0 ~/.local/tools/blender/blender -b --python-exit-code 1 -P engine3d/blender_lyric_studio/render_lyric_3d.py -- --full
"""
import math
import sys
from pathlib import Path
import bpy
import mathutils

STUDIO = Path(__file__).resolve().parent
CHARS = STUDIO / "assets" / "chars"
ANIMS = STUDIO / "assets" / "anims"
ENVS = STUDIO / "assets" / "env"
FRAMES_DIR = STUDIO / "frames"
VERIFY_DIR = STUDIO / "verify"

FPS = 24
RES_X, RES_Y = 720, 1280
EEVEE_SAMPLES = 10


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
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.05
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


def make_hdri_world(hdr_name="shanghai_bund_2k.hdr", rot_z_deg=25.0, strength=0.85):
    """Real-world 360 HDRI sky + skyline panorama driving authentic reflections and night atmosphere."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("RealHDRIWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
    mp.inputs["Location"].default_value = (0.0, 0.0, -0.04)

    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(ENVS / hdr_name))

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def make_wet_asphalt_mat():
    """Realistic multi-scale procedural wet asphalt shader with specular rain puddles & bump grain."""
    m = bpy.data.materials.new("RealWetAsphalt")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Coarse puddle mask
    noise_puddle = nt.nodes.new("ShaderNodeTexNoise")
    noise_puddle.inputs["Scale"].default_value = 0.35
    noise_puddle.inputs["Detail"].default_value = 6.0
    noise_puddle.inputs["Roughness"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1.0)  # mirror-wet puddle
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)  # damp coarse asphalt

    # Fine tarmac grain bump
    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.inputs["Scale"].default_value = 55.0
    noise_grain.inputs["Detail"].default_value = 8.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.02

    bsdf.inputs["Base Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.08

    nt.links.new(tc.outputs["Object"], noise_puddle.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_grain.inputs["Vector"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise_grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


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


def loop_action_nla(obj, action, start_frame, end_frame, speed=1.0):
    if not obj.animation_data:
        obj.animation_data_create()
    obj.animation_data.action = None
    track = obj.animation_data.nla_tracks.new()
    strip = track.strips.new(action.name, int(start_frame), action)
    strip.frame_start = start_frame
    strip.frame_end = end_frame
    strip.scale = 1.0 / speed
    dur = max(action.frame_range[1] - action.frame_range[0], 1.0)
    strip.repeat = ((end_frame - start_frame) * speed) / dur + 0.5
    return strip


def load_human_lead(anim_glb="M_Walk_001.glb", start_f=1, end_f=218, speed=1.0, sunglasses=True):
    """Load realistic human lead (readyplayerme.glb without bowler/beard), warm natural skin,
    dark tailored jacket, swept hair + optional silver shades, and full RPM skeletal locomotion."""
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(CHARS / "readyplayerme.glb"))
    for rm_name in ("Wolf3D_Headwear", "Wolf3D_Beard"):
        o = bpy.data.objects.get(rm_name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.rotation_mode = "XYZ"

    for o in objs:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes:
                continue
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            if "Skin" in m.name or "Wolf3D_Body" in m.name:
                in_sock = bsdf.inputs["Base Color"]
                if in_sock.is_linked:
                    src_out = in_sock.links[0].from_socket
                    nt.links.remove(in_sock.links[0])
                    mix = nt.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 0.60
                    mix.inputs["B"].default_value = (0.78, 0.60, 0.48, 1.0)
                    nt.links.new(src_out, mix.inputs["A"])
                    nt.links.new(mix.outputs["Result"], in_sock)
                bsdf.inputs["Roughness"].default_value = 0.54
            elif "Outfit_Top" in m.name:
                for l in list(nt.links):
                    if l.to_node == bsdf and l.to_socket.name == "Base Color":
                        nt.links.remove(l)
                bsdf.inputs["Base Color"].default_value = (0.020, 0.024, 0.032, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.22
                bsdf.inputs["Roughness"].default_value = 0.36
                bsdf.inputs["Coat Weight"].default_value = 0.14
            elif "Outfit_Bottom" in m.name or "Outfit_Footwear" in m.name:
                for l in list(nt.links):
                    if l.to_node == bsdf and l.to_socket.name == "Base Color":
                        nt.links.remove(l)
                bsdf.inputs["Base Color"].default_value = (0.010, 0.012, 0.018, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.34

    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    hd_pos = (arm.matrix_world @ arm.pose.bones["Head"].matrix).translation
    hd_anc = anchor_bone_no_scale(arm, "Head")
    bpy.context.view_layer.update()

    hair_m = make_mat("HeroHair", (0.012, 0.012, 0.015), roughness=0.78)
    silver_m = make_mat("ShadeSilver", (0.82, 0.85, 0.90), metallic=0.95, roughness=0.14)
    lens_m = make_mat("ShadeLens", (0.01, 0.012, 0.018), metallic=0.95, roughness=0.04)

    for rad, loc, sc in [
        (0.106, (hd_pos.x, hd_pos.y + 0.012, hd_pos.z + 0.106), (0.98, 1.16, 0.90)),
        (0.074, (hd_pos.x, hd_pos.y - 0.022, hd_pos.z + 0.142), (0.92, 1.18, 0.72)),
        (0.056, (hd_pos.x, hd_pos.y - 0.036, hd_pos.z + 0.130), (1.02, 0.95, 0.42)),
        (0.022, (hd_pos.x - 0.076, hd_pos.y - 0.012, hd_pos.z + 0.068), (0.35, 0.85, 1.45)),
        (0.022, (hd_pos.x + 0.076, hd_pos.y - 0.012, hd_pos.z + 0.068), (0.35, 0.85, 1.45)),
    ]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=rad, location=loc)
        p = bpy.context.active_object
        p.scale = sc
        bpy.ops.object.shade_smooth()
        p.data.materials.append(hair_m)
        bpy.context.view_layer.update()
        p.parent = hd_anc
        p.matrix_parent_inverse = hd_anc.matrix_world.inverted()

    if sunglasses:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hd_pos.x, hd_pos.y - 0.094, hd_pos.z + 0.088))
        fr = bpy.context.active_object
        fr.scale = (0.142, 0.022, 0.036)
        fr.modifiers.new("Bevel", "BEVEL").width = 0.14
        fr.data.materials.append(silver_m)
        bpy.context.view_layer.update()
        fr.parent = hd_anc
        fr.matrix_parent_inverse = hd_anc.matrix_world.inverted()

        for lx in (-0.034, 0.034):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hd_pos.x + lx, hd_pos.y - 0.099, hd_pos.z + 0.088))
            ln = bpy.context.active_object
            ln.scale = (0.054, 0.016, 0.026)
            ln.modifiers.new("Bevel", "BEVEL").width = 0.16
            ln.data.materials.append(lens_m)
            bpy.context.view_layer.update()
            ln.parent = hd_anc
            ln.matrix_parent_inverse = hd_anc.matrix_world.inverted()

    before_a = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(ANIMS / anim_glb))
    anim_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before_a]
    amap = {}
    for o in anim_objs:
        if o.type == "MESH":
            o.hide_render = True
        amap[o.name.split(".")[0]] = o
        if o.animation_data and o.animation_data.action:
            loop_action_nla(o, o.animation_data.action, start_f, end_f, speed=speed)

    for pb in arm.pose.bones:
        src = amap.get(pb.name)
        if not src:
            continue
        bpy.ops.object.empty_add(type="PLAIN_AXES")
        off = bpy.context.active_object
        off.parent = src
        off.rotation_mode = "XYZ"
        off.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        cr = pb.constraints.new("COPY_ROTATION")
        cr.target = off
        cr.target_space = "WORLD"
        cr.owner_space = "WORLD"
        if pb.name == "Hips":
            cl = pb.constraints.new("COPY_LOCATION")
            cl.target = src
            cl.target_space = "WORLD"
            cl.owner_space = "WORLD"
            cl.use_x = False
            cl.use_y = False
            cl.use_z = True

    return arm


def build_real_night_boulevard():
    """Realistic wet asphalt avenue, dashed lane marks, highway steel guardrails, & warm streetlamps."""
    asphalt_m = make_wet_asphalt_mat()
    bpy.ops.mesh.primitive_plane_add(size=140, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(asphalt_m)

    curb_m = make_mat("CurbConcrete", (0.09, 0.095, 0.105), roughness=0.82)
    steel_m = make_mat("GuardrailSteel", (0.28, 0.30, 0.34), metallic=0.85, roughness=0.35)
    stripe_m = make_mat("LaneStripe", (0.65, 0.52, 0.18), roughness=0.65)
    lamp_bulb_m = make_mat("SodiumLamp", (1.0, 0.68, 0.32), emission=(1.0, 0.62, 0.25), em_strength=18.0)

    # Dashed lane center markings along street
    for yi in range(-28, 36, 5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, yi, 0.008))
        s = bpy.context.active_object
        s.scale = (0.14, 2.2, 0.015)
        s.data.materials.append(stripe_m)

    # Sidewalk curbs + metallic highway guardrails on both sides
    for sx in (-4.8, 4.8):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * 1.15, 0, 0.08))
        cb = bpy.context.active_object
        cb.scale = (2.2, 120.0, 0.16)
        cb.data.materials.append(curb_m)

        # Highway guardrail horizontal beam + posts
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * 0.92, 0, 0.62))
        rail = bpy.context.active_object
        rail.scale = (0.08, 120.0, 0.22)
        rail.data.materials.append(steel_m)
        for py in range(-32, 36, 4):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * 0.92, py, 0.34))
            pst = bpy.context.active_object
            pst.scale = (0.10, 0.10, 0.68)
            pst.data.materials.append(steel_m)

    # Tall streetlamps casting real warm sodium pools across puddles
    for idx, ly in enumerate(range(-24, 34, 14)):
        side = -1 if idx % 2 == 0 else 1
        lx = side * 4.9
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=5.4, location=(lx, ly, 2.7))
        bpy.context.active_object.data.materials.append(steel_m)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(lx - side * 0.7, ly, 5.3))
        arm = bpy.context.active_object
        arm.scale = (1.5, 0.10, 0.10)
        arm.data.materials.append(steel_m)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(lx - side * 1.2, ly, 5.20))
        bulb = bpy.context.active_object
        bulb.scale = (0.42, 0.22, 0.08)
        bulb.data.materials.append(lamp_bulb_m)
        bpy.ops.object.light_add(type="SPOT", location=(lx - side * 1.2, ly, 5.1))
        sp = bpy.context.active_object
        sp.data.energy = 850.0
        sp.data.color = (1.0, 0.68, 0.35)
        sp.data.spot_size = math.radians(105)
        sp.data.spot_blend = 0.65


def spawn_ferrari(location, rotation_z=0.0, headlights=True):
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(ENVS / "ferrari.glb"))
    objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location)
    root = bpy.context.active_object
    root.rotation_euler = (0, 0, rotation_z)
    for o in objs:
        if o.parent is None:
            o.parent = root
    if headlights:
        # Ferrari nose faces +Y at rotation_z=0
        for hx in (-0.72, 0.72):
            bpy.ops.object.light_add(type="SPOT")
            hl = bpy.context.active_object
            hl.data.energy = 1600.0
            hl.data.color = (0.88, 0.95, 1.0)
            hl.data.spot_size = math.radians(58)
            hl.data.spot_blend = 0.5
            hl.parent = root
            hl.location = (hx, 2.25, 0.62)
            hl.rotation_euler = (math.radians(-84), 0, 0)
    return root


def build_scene1(preview=False):
    """Scene 1 (1..218): Midnight wet boulevard solo walk + real night skyline HDRI + parked Ferrari."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_hdri_world("shanghai_bund_2k.hdr", rot_z_deg=95.0, strength=0.95)
    build_real_night_boulevard()

    # Subtle moon/sky directional light
    bpy.ops.object.light_add(type="SUN", location=(6, -8, 20))
    sun = bpy.context.active_object
    sun.rotation_euler = (math.radians(52), math.radians(20), math.radians(-18))
    sun.data.energy = 1.1
    sun.data.color = (0.55, 0.72, 1.0)

    spawn_ferrari(location=(2.2, 6.5, 0.0), rotation_z=math.radians(196), headlights=True)

    hero = load_human_lead(anim_glb="M_Walk_001.glb", start_f=1, end_f=218, speed=0.95, sunglasses=True)
    hero.location = (-0.6, 5.0, 0.0)
    hero.keyframe_insert(data_path="location", frame=1)
    hero.location = (-0.6, -2.5, 0.0)
    hero.keyframe_insert(data_path="location", frame=218)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.5, 4.8, 1.18))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=1)
    target.location = (-0.5, -2.5, 1.25)
    target.keyframe_insert(data_path="location", frame=218)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 35
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 2.8
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (-1.9, 1.2, 1.32)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (0.85, -5.6, 1.18)
    cam.keyframe_insert(data_path="location", frame=218)

    if preview:
        sc.frame_set(110)
        sc.render.filepath = str(VERIFY_DIR / "lyric_s1_boulevard.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 1
        sc.frame_end = 218
        sc.render.filepath = str(FRAMES_DIR / "s1_")
        bpy.ops.render.render(animation=True)


def build_scene2(preview=False):
    """Scene 2 (219..360): Sleek noir corridor (`hallway.glb` floor leveled to Z=0) on Sajan Sajan drop."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_hdri_world("shanghai_bund_1k.hdr", rot_z_deg=0.0, strength=0.35)

    bpy.ops.import_scene.gltf(filepath=str(ENVS / "hallway.glb"))
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.x -= 20.1
            o.location.z += 2.9582

    # Warm amber overhead & crimson-teal noir rim lights inside corridor
    for py, col, eng in [(2.0, (1.0, 0.58, 0.25), 140), (7.5, (0.15, 0.72, 1.0), 180), (13.0, (1.0, 0.22, 0.15), 240)]:
        bpy.ops.object.light_add(type="POINT", location=(0.0, py, 2.35))
        l = bpy.context.active_object
        l.data.energy = eng
        l.data.color = col

    hero = load_human_lead(anim_glb="M_Walk_001.glb", start_f=219, end_f=360, speed=1.12, sunglasses=True)
    hero.location = (0.0, 8.5, 0.0)
    hero.keyframe_insert(data_path="location", frame=219)
    hero.location = (0.0, 2.2, 0.0)
    hero.keyframe_insert(data_path="location", frame=360)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 8.5, 1.25))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=219)
    target.location = (0.0, 2.2, 1.28)
    target.keyframe_insert(data_path="location", frame=360)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 30
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (0.55, 5.2, 1.15)
    cam.keyframe_insert(data_path="location", frame=219)
    cam.location = (-0.55, -0.4, 1.08)
    cam.keyframe_insert(data_path="location", frame=360)

    if preview:
        sc.frame_set(290)
        sc.render.filepath = str(VERIFY_DIR / "lyric_s2_hallway.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 219
        sc.frame_end = 360
        sc.render.filepath = str(FRAMES_DIR / "s2_")
        bpy.ops.render.render(animation=True)


def build_scene3(preview=False):
    """Scene 3 (361..528): Climax night street sprint (`M_Run_001.glb`) with moving Ferrari headlights behind."""
    clear_scene()
    sc = setup_render_and_compositor()
    make_hdri_world("shanghai_bund_2k.hdr", rot_z_deg=115.0, strength=1.05)
    build_real_night_boulevard()

    bpy.ops.object.light_add(type="SUN", location=(-6, -10, 22))
    sun = bpy.context.active_object
    sun.rotation_euler = (math.radians(48), math.radians(-22), math.radians(15))
    sun.data.energy = 1.2
    sun.data.color = (0.58, 0.78, 1.0)

    # Ferrari racing forward (-Y -> rotation_z = pi) with blazing headlights slicing behind sprinting hero!
    car = spawn_ferrari(location=(2.1, 22.0, 0.0), rotation_z=math.pi, headlights=True)
    car.keyframe_insert(data_path="location", frame=361)
    car.location = (2.1, 1.5, 0.0)
    car.keyframe_insert(data_path="location", frame=528)

    hero = load_human_lead(anim_glb="M_Run_001.glb", start_f=361, end_f=528, speed=1.15, sunglasses=True)
    hero.location = (-0.8, 12.0, 0.0)
    hero.keyframe_insert(data_path="location", frame=361)
    hero.location = (-0.8, -4.0, 0.0)
    hero.keyframe_insert(data_path="location", frame=528)

    bpy.ops.object.light_add(type="POINT")
    hl = bpy.context.active_object
    hl.data.energy = 140.0
    hl.data.color = (0.85, 0.90, 1.0)
    hl.parent = hero
    hl.location = (-1.6, -2.4, 2.2)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-0.6, 12.0, 1.15))
    target = bpy.context.active_object
    target.keyframe_insert(data_path="location", frame=361)
    target.location = (-0.6, -4.0, 1.18)
    target.keyframe_insert(data_path="location", frame=528)

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 28
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 2.8
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    cam.location = (-1.75, 8.6, 0.95)
    cam.keyframe_insert(data_path="location", frame=361)
    cam.location = (0.45, -7.2, 1.02)
    cam.keyframe_insert(data_path="location", frame=528)

    if preview:
        sc.frame_set(445)
        sc.render.filepath = str(VERIFY_DIR / "lyric_s3_sprint.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start = 361
        sc.frame_end = 528
        sc.render.filepath = str(FRAMES_DIR / "s3_")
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
    print(f"RENDER_MODE={mode}_COMPLETE")


if __name__ == "__main__":
    main()
