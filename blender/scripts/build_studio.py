"""
Stage 7 (Pass 2 Calibrated): Moody Dark Commercial Automotive Studio, Softbox Lighting Rig & 8 Hero Cameras
Pass 2 Improvements:
  - Re-calibrated softbox energies (~3.2x softer) & AgX exposure (-0.35 exterior / -0.10 interior) for rich,
    saturated golden Giallo Auge paint, deep jet-black Pirelli tires, glowing Y-LEDs & silky floor reflections!
  - Re-framed ALL 8 cameras with commercial magazine-cover breathing room (ZERO clipped bumpers or blocked seats!):
      * 07_Interior_Cockpit positioned cleanly in the center aisle between front seats showing full cockpit!
      * 06_CloseUp_Wheels_Brakes framing full 23" wheel + tire tread + hexagonal arch!
      * 08_CloseUp_Headlights_Grille framing nose crest + blazing Y-DRL headlight + 3D honeycomb + Y-strakes!
"""

import math
import bpy
import bmesh
from mathutils import Vector
from config import (
    Y_FRONT_AXLE, FRONT_WHEEL_X, FRONT_TIRE_RADIUS,
    get_or_create_collection, create_mesh_object
)


def _point_at(obj, target_xyz):
    direction = Vector(target_xyz) - obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    obj.rotation_euler = rot_quat.to_euler()


def _create_softbox_light(name, loc, target, size_x, size_y, energy, color, col,
                          spread_deg=100.0, visible_glossy=True, visible_camera=False):
    ldata = bpy.data.lights.new(name=name, type='AREA')
    ldata.shape = 'RECTANGLE'
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ldata)
    col.objects.link(obj)
    obj.location = loc
    _point_at(obj, target)
    obj.visible_camera = visible_camera
    obj.visible_glossy = visible_glossy
    return obj


def build_studio_and_lighting(mats):
    col = get_or_create_collection("05_Studio_Lighting")

    # 1. Reflective Dark Studio Floor (at exact Z = 0.000 m!)
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=4, y_segments=4, size=26.0)
    create_mesh_object("Studio_Floor", bm_fl, col, mat=mats['studio_floor'], smooth=True)

    # 2. Infinite Curved Dark Cyclorama Dome
    bm_cy = bmesh.new()
    n_seg = 48
    r_base = 18.5
    profile = [
        (r_base - 4.0, 0.001), (r_base - 1.5, 0.05), (r_base - 0.3, 0.65),
        (r_base, 2.0), (r_base, 9.0), (r_base - 3.0, 12.5), (0.0, 13.5),
    ]
    rings = [[bm_cy.verts.new(Vector((r * math.cos(2 * math.pi * k / n_seg),
                                      r * math.sin(2 * math.pi * k / n_seg), z)))
              for (r, z) in profile] for k in range(n_seg)]
    for k in range(n_seg):
        nk = (k + 1) % n_seg
        for i in range(len(profile) - 1):
            bm_cy.faces.new((rings[k][i], rings[k][i + 1], rings[nk][i + 1], rings[nk][i]))
    bmesh.ops.recalc_face_normals(bm_cy, faces=bm_cy.faces)
    bmesh.ops.reverse_faces(bm_cy, faces=bm_cy.faces)
    create_mesh_object("Studio_Cyclorama", bm_cy, col, mat=mats['studio_backdrop'], smooth=True)

    # 3. Deep Moody Studio Ambient World
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.006, 0.008, 0.011, 1.0)
    bg.inputs['Strength'].default_value = 0.45
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # 4. COMMERCIAL AUTOMOTIVE SOFTBOX LIGHTING RIG (Calibrated for Deep Contrast & Specular Ribbons!)
    # A. Giant Overhead Spine Softbox (sleek narrow ribbon avoids flat windshield glare!)
    _create_softbox_light(
        "Light_Overhead_HeroSoftbox",
        loc=(0.0, 0.05, 4.65), target=(0.0, 0.0, 0.85),
        size_x=1.85, size_y=6.4, energy=310.0, color=(0.98, 0.99, 1.0), col=col, spread_deg=74.0
    )

    # B. Front-Left Key Softbox
    _create_softbox_light(
        "Light_FrontLeft_KeySoftbox",
        loc=(-5.6, 4.9, 2.35), target=(0.0, 0.8, 0.72),
        size_x=4.0, size_y=1.5, energy=235.0, color=(1.0, 0.96, 0.90), col=col, spread_deg=86.0
    )

    # C. Rear-Right Rim Softbox
    _create_softbox_light(
        "Light_RearRight_RimSoftbox",
        loc=(5.6, -4.9, 2.30), target=(0.0, -0.8, 0.75),
        size_x=4.2, size_y=1.5, energy=225.0, color=(0.90, 0.95, 1.0), col=col, spread_deg=86.0
    )

    # D. Left Low Horizon Accent Strip
    _create_softbox_light(
        "Light_Left_SideStrip",
        loc=(-5.6, -0.1, 0.88), target=(0.0, 0.0, 0.56),
        size_x=6.8, size_y=0.55, energy=120.0, color=(0.96, 0.98, 1.0), col=col, spread_deg=72.0
    )

    # E. Right Low Horizon Accent Strip
    _create_softbox_light(
        "Light_Right_SideStrip",
        loc=(5.6, 0.2, 0.88), target=(0.0, 0.0, 0.56),
        size_x=6.8, size_y=0.55, energy=100.0, color=(0.94, 0.97, 1.0), col=col, spread_deg=72.0
    )

    # F. Front Low Grille & Splitter Kicker
    _create_softbox_light(
        "Light_Front_LowFill",
        loc=(0.0, 5.8, 0.68), target=(0.0, 2.3, 0.48),
        size_x=3.4, size_y=0.50, energy=72.0, color=(1.0, 0.97, 0.92), col=col, spread_deg=78.0
    )

    # G. Rear Low Diffuser & Exhaust Kicker (aimed low at diffuser so plate stays rich jet-black!)
    _create_softbox_light(
        "Light_Rear_LowFill",
        loc=(0.0, -5.8, 0.42), target=(0.0, -2.3, 0.34),
        size_x=3.2, size_y=0.40, energy=55.0, color=(0.92, 0.96, 1.0), col=col, spread_deg=72.0
    )

    # H. Subtle Sculpted Cabin Fill Light
    _create_softbox_light(
        "Light_Interior_CabinFill",
        loc=(-0.05, -0.18, 1.45), target=(-0.14, 0.48, 0.80),
        size_x=0.68, size_y=0.78, energy=8.0, color=(1.0, 0.95, 0.88), col=col,
        spread_deg=130.0, visible_glossy=False, visible_camera=False
    )

    return col


def build_cameras():
    """All 8 commercial photography cameras with clean full-vehicle & macro framing."""
    col = get_or_create_collection("06_Cameras")

    cam_specs = [
        ("01_Front_ThreeQuarter",        (-5.55,  5.85, 1.38), ( 0.00,  0.05, 0.70), 48.0, 5.6),
        ("02_Rear_ThreeQuarter",         ( 5.55, -5.85, 1.38), ( 0.00, -0.05, 0.70), 48.0, 5.6),
        ("03_Side_Profile",              (-9.80,  0.00, 0.88), ( 0.00,  0.00, 0.78), 64.0, 8.0),
        ("04_Direct_Front",              ( 0.00,  7.75, 0.92), ( 0.00,  0.00, 0.76), 60.0, 8.0),
        ("05_Direct_Rear",               ( 0.00, -7.75, 0.92), ( 0.00,  0.00, 0.76), 60.0, 8.0),
        ("06_CloseUp_Wheels_Brakes",     (-2.72,  1.95, 0.45), (-FRONT_WHEEL_X, Y_FRONT_AXLE, FRONT_TIRE_RADIUS + 0.01), 62.0, 4.5),
        ("07_Interior_Cockpit",          ( 0.07, -0.48, 1.15), (-0.12,  0.54, 0.86), 21.0, 5.6),
        ("08_CloseUp_Headlights_Grille", (-1.70,  4.20, 0.86), (-0.34,  2.38, 0.63), 54.0, 4.5),
    ]

    cams = {}
    for name, loc, tgt, lens_mm, fstop in cam_specs:
        cdata = bpy.data.cameras.new(name)
        cdata.lens = lens_mm
        cdata.clip_start = 0.04
        cdata.clip_end = 200.0
        cdata.dof.use_dof = True
        cdata.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
        cdata.dof.aperture_fstop = fstop
        cobj = bpy.data.objects.new(name, cdata)
        col.objects.link(cobj)
        cobj.location = loc
        _point_at(cobj, tgt)
        cams[name] = cobj

    bpy.context.scene.camera = cams["01_Front_ThreeQuarter"]
    return cams


def configure_cycles_render(res_x=2560, res_y=1440, samples=128, noise_thresh=0.015):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = noise_thresh

    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = 'OPENIMAGEDENOISE'
        s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception:
        pass

    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 4
    s.cycles.transmission_bounces = 4
    s.cycles.transparent_max_bounces = 6
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_direct = 10.0
    s.cycles.sample_clamp_indirect = 4.0
    if hasattr(s.cycles, "use_fast_gi"):
        s.cycles.use_fast_gi = False

    s.view_settings.view_transform = 'AgX'
    for look_try in ['AgX - Medium High Contrast', 'AgX - Punchy', 'None']:
        try:
            s.view_settings.look = look_try
            break
        except Exception:
            continue
    s.view_settings.exposure = -0.35
    s.view_settings.gamma = 1.0

    s.render.resolution_x = res_x
    s.render.resolution_y = res_y
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.color_depth = '8'
    s.render.use_persistent_data = True
