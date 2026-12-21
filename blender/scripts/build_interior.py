"""
Stage 5: Complete Luxury Lamborghini Urus Interior & Cockpit (LHD, Driver at -X, Passenger at +X)
Built to Dedicated Interior Hero Shot (#7) Quality Standard:
  - Sculpted Two-Tier Y-Wing Leather Dashboard with Giallo Taurus Yellow Contrast Trim & Ambient LEDs
  - 4 Iconic Hexagonal AC Vents (Brushed Aluminum Hex Bezels + Internal Louvers)
  - Hooded Instrument Binnacle with 12.3" Glowing CORSA Digital Gauge Cluster
  - Dual Touchscreen Center Stack (10.1" Upper LIS Infotainment + 8.6" Lower Climate Display)
  - Climbing Center Console with Aviation-Inspired Tamburo Control Unit
    (Red Flip-Up Start/Stop Cover, ANIMA Drive Selector, EGO Selector, Jet-Throttle Reverse Handle)
  - Flat-Bottom 3-Spoke Lamborghini Sports Steering Wheel (Yellow 12-o'clock Stripe, Bull Crest Hub,
    Multifunction Switches, Brushed Aluminum Column-Mounted Paddle Shifters & Stalks)
  - Front & Rear Sculpted Q-Citura Hexagonal-Quilted Sports Seats (Yellow Contrast Bolsters & Headrest Crests)
  - Inner Door Panels (Leather Armrests, Hexagonal Aluminum Pull Handles, Speaker Grilles, Ambient LEDs)
  - Brushed Stainless Sport Pedals, Seat Belts, Floor Carpeting & Mats, Alcantara Headliner, Rearview Mirror
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from config import (
    get_or_create_collection, create_mesh_object, build_loft_grid,
    add_mirror, add_subsurf, add_solidify, add_bevel, set_smooth
)


def _add_box(bm, center, size, rot_euler=(0.0, 0.0, 0.0)):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=ret['verts'])
    if any(abs(a) > 1e-6 for a in rot_euler):
        mat = Euler(rot_euler, 'XYZ').to_matrix()
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=mat, verts=ret['verts'])
    bmesh.ops.translate(bm, vec=center, verts=ret['verts'])
    return ret['verts']


def _create_uv_panel(name, center, width, height, tilt_x_deg, col, mat, facing_neg_y=True):
    """Create a crisp UV-mapped rectangular screen or badge facing toward the cabin (-Y)."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    # Local quad in XZ plane facing -Y
    if facing_neg_y:
        local = [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]
    else:
        local = [(hw, 0, -hh), (-hw, 0, -hh), (-hw, 0, hh), (hw, 0, hh)]
    rot = Matrix.Rotation(math.radians(tilt_x_deg), 4, 'X')
    c = Vector(center)
    vs = [bm.verts.new(c + (rot @ Vector(p))) for p in local]
    f = bm.faces.new(tuple(vs))
    uv_l = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, col, mat=mat, smooth=False)


def _build_hex_vent(bm_bezel, bm_louvers, center, radius=0.052, depth=0.045, tilt_x=0.0, tilt_z=0.0):
    """Add an iconic Lamborghini hexagonal AC vent with metallic bezel and internal dark louvers."""
    c = Vector(center)
    rot = (Matrix.Rotation(math.radians(tilt_z), 4, 'Z') @ Matrix.Rotation(math.radians(tilt_x), 4, 'X'))
    r_out = radius
    r_in = radius * 0.78
    vf_o, vf_i, vb_o, vb_i = [], [], [], []
    for k in range(6):
        ang = math.radians(60 * k)
        ca, sa = math.cos(ang), math.sin(ang)
        vf_o.append(bm_bezel.verts.new(c + rot @ Vector((r_out * ca, -depth * 0.5, r_out * sa * 0.86))))
        vf_i.append(bm_bezel.verts.new(c + rot @ Vector((r_in * ca,  -depth * 0.5, r_in * sa * 0.86))))
        vb_o.append(bm_bezel.verts.new(c + rot @ Vector((r_out * ca,  depth * 0.5, r_out * sa * 0.86))))
        vb_i.append(bm_bezel.verts.new(c + rot @ Vector((r_in * ca,   depth * 0.5, r_in * sa * 0.86))))
    for k in range(6):
        nk = (k + 1) % 6
        bm_bezel.faces.new((vf_o[k], vf_o[nk], vf_i[nk], vf_i[k]))
        bm_bezel.faces.new((vf_o[k], vb_o[k], vb_o[nk], vf_o[nk]))
        bm_bezel.faces.new((vf_i[k], vf_i[nk], vb_i[nk], vb_i[k]))

    # 4 horizontal dark slats inside the hex vent
    for s in [-0.45, -0.15, 0.15, 0.45]:
        ret = bmesh.ops.create_cube(bm_louvers, size=1.0)
        bmesh.ops.scale(bm_louvers, vec=(r_in * 1.65, depth * 0.7, 0.004), verts=ret['verts'])
        bmesh.ops.translate(bm_louvers, vec=(0.0, 0.006, s * r_in * 0.85), verts=ret['verts'])
        bmesh.ops.transform(bm_louvers, matrix=Matrix.Translation(c) @ rot, verts=ret['verts'])


def build_dashboard_and_console(col, mats):
    """Sculpted Lamborghini Y-wing dashboard, 4 hex vents, digital cluster, dual screens, & Tamburo console."""
    objs = []

    # 1. Sculpted Upper Leather Dashboard Cowl (spans full width X = -0.80..+0.80, Y = +0.52..+1.06)
    x_dash = [0.0, 0.14, 0.28, 0.44, 0.60, 0.74, 0.81]
    dash_grid = []
    for x in x_dash:
        # Sweeps gracefully slightly rearward at outer door corners
        y_edge = 0.54 - 0.07 * ((x / 0.81) ** 2)
        z_top = 1.055 - 0.025 * ((x / 0.81) ** 2)
        # Sculpted double-wing dashboard cross-section from windshield base -> upper brow -> lower face
        dash_grid.append([
            (x, 1.06, z_top - 0.012),
            (x, 0.80, z_top + 0.008),
            (x, y_edge + 0.04, z_top + 0.004),
            (x, y_edge, z_top - 0.055),
            (x, y_edge + 0.04, z_top - 0.155),
            (x, y_edge + 0.10, z_top - 0.265),
            (x, 0.96, 0.72),
        ])
    dash = build_loft_grid("Interior_Dashboard_Main", dash_grid, col, mat=mats['leather_black'],
                           creased_cols=[2, 3, 4], crease_val=0.72)
    add_mirror(dash, 'X', use_clip=True)
    add_subsurf(dash, levels=2, render_levels=2)
    objs.append(dash)

    # Iconic Y-Wing Brushed Carbon & Yellow Leather Accent Trim across Dashboard Face
    y_trim_grid = []
    for x in [0.16, 0.30, 0.46, 0.62, 0.76]:
        ye = 0.528 - 0.07 * ((x / 0.81) ** 2)
        zt = 0.935 + 0.028 * ((x - 0.16) / 0.60)
        y_trim_grid.append([
            (x, ye + 0.025, zt - 0.022),
            (x, ye - 0.008, zt - 0.014),
            (x, ye - 0.008, zt + 0.016),
            (x, ye + 0.025, zt + 0.022),
        ])
    d_trim = build_loft_grid("Interior_Dash_CarbonWing", y_trim_grid, col, mat=mats['carbon'],
                             close_v=True, creased_cols=[1, 2], crease_val=0.85)
    add_mirror(d_trim, 'X', use_clip=False)
    objs.append(d_trim)

    # Glowing Warm Amber/Yellow Ambient LED Light Strip tucked under the Y-Wing Trim!
    amb_grid = []
    for x in [0.17, 0.35, 0.55, 0.74]:
        ye = 0.522 - 0.07 * ((x / 0.81) ** 2)
        zt = 0.918 + 0.028 * ((x - 0.16) / 0.60)
        amb_grid.append([
            (x, ye, zt - 0.003),
            (x, ye - 0.005, zt - 0.003),
            (x, ye - 0.005, zt + 0.003),
            (x, ye, zt + 0.003),
        ])
    amb = build_loft_grid("Interior_Dash_AmbientLED", amb_grid, col, mat=mats['led_ambient'], close_v=True)
    add_mirror(amb, 'X', use_clip=False)
    objs.append(amb)

    # 2. Hooded Driver Instrument Binnacle (LHD: X = -0.39) + 12.3" CORSA Digital Cluster Display!
    bm_bin = bmesh.new()
    # Arched trapezoidal Lamborghini instrument hood
    bx = -0.39
    bin_pts = [
        (bx - 0.21, 0.52, 0.95), (bx - 0.18, 0.48, 1.09),
        (bx + 0.18, 0.48, 1.09), (bx + 0.21, 0.52, 0.95)
    ]
    vf = [bm_bin.verts.new(Vector(p)) for p in bin_pts]
    vb = [bm_bin.verts.new(Vector((p[0], p[1] + 0.24, p[2] + 0.005))) for p in bin_pts]
    for i in range(3):
        bm_bin.faces.new((vf[i], vf[i + 1], vb[i + 1], vb[i]))
    bmesh.ops.recalc_face_normals(bm_bin, faces=bm_bin.faces)
    binnacle = create_mesh_object("Interior_Instrument_Binnacle", bm_bin, col, mat=mats['leather_black'], smooth=True)
    add_solidify(binnacle, thickness=0.018, offset=1.0)
    add_subsurf(binnacle, levels=2, render_levels=2)
    objs.append(binnacle)

    # 12.3" Glowing Digital Cluster Screen (315 mm x 118 mm) clearly visible inside arched binnacle!
    objs.append(_create_uv_panel("Interior_Screen_Cluster", (bx, 0.502, 1.008), 0.315, 0.118, tilt_x_deg=-10.0,
                                 col=col, mat=mats['screen_cluster']))

    # 3. 4 Iconic Hexagonal AC Vents (Twin Center + Driver/Passenger Outboard!)
    bm_vb = bmesh.new()
    bm_vl = bmesh.new()
    _build_hex_vent(bm_vb, bm_vl, (-0.072, 0.525, 1.012), radius=0.046, depth=0.042, tilt_x=-8)
    _build_hex_vent(bm_vb, bm_vl, ( 0.072, 0.525, 1.012), radius=0.046, depth=0.042, tilt_x=-8)
    _build_hex_vent(bm_vb, bm_vl, (-0.670, 0.480, 0.985), radius=0.050, depth=0.042, tilt_x=-5, tilt_z=12)
    _build_hex_vent(bm_vb, bm_vl, ( 0.670, 0.480, 0.985), radius=0.050, depth=0.042, tilt_x=-5, tilt_z=-12)
    bmesh.ops.recalc_face_normals(bm_vb, faces=bm_vb.faces)
    bmesh.ops.recalc_face_normals(bm_vl, faces=bm_vl.faces)
    v_bez = create_mesh_object("Interior_HexVents_Bezel", bm_vb, col, mat=mats['brushed_alu'], smooth=True)
    add_bevel(v_bez, width=0.0018, segments=2)
    v_louv = create_mesh_object("Interior_HexVents_Louvers", bm_vl, col, mat=mats['satin_black'], smooth=False)
    objs.extend([v_bez, v_louv])

    # 4. Dual Touchscreen Center Stack (10.1" Upper LIS + 8.6" Lower Climate Screen) + Carbon Frame
    bm_cs = bmesh.new()
    _add_box(bm_cs, (0.0, 0.535, 0.875), (0.295, 0.042, 0.165), (math.radians(-14), 0, 0))
    _add_box(bm_cs, (0.0, 0.478, 0.720), (0.275, 0.042, 0.145), (math.radians(-38), 0, 0))
    bmesh.ops.recalc_face_normals(bm_cs, faces=bm_cs.faces)
    cs_frame = create_mesh_object("Interior_CenterStack_Frame", bm_cs, col, mat=mats['carbon'], smooth=True)
    add_bevel(cs_frame, width=0.004, segments=2)
    objs.append(cs_frame)

    objs.append(_create_uv_panel("Interior_Screen_UpperLIS", (0.0, 0.506, 0.878), 0.258, 0.135, tilt_x_deg=-14.0,
                                 col=col, mat=mats['screen_upper']))
    objs.append(_create_uv_panel("Interior_Screen_LowerClimate", (0.0, 0.452, 0.735), 0.235, 0.115, tilt_x_deg=-38.0,
                                 col=col, mat=mats['screen_lower']))

    # 5. Climbing Center Console Tunnel + Iconic Aviation-Inspired TAMBURO Selector Unit!
    bm_con = bmesh.new()
    # Main leather-wrapped tunnel body from dashboard down between front seats
    con_secs = [
        (0.46, 0.36, 0.69, 0.185),
        (0.28, 0.36, 0.65, 0.175),
        (0.05, 0.36, 0.64, 0.175),
        (-0.35, 0.36, 0.66, 0.180),
        (-0.68, 0.36, 0.64, 0.165),
    ]
    c_rings = []
    for cy, zb, zt, hw in con_secs:
        c_rings.append([bm_con.verts.new(Vector(p)) for p in [
            (-hw, cy, zb), (hw, cy, zb), (hw * 0.92, cy, zt), (-hw * 0.92, cy, zt)
        ]])
    for i in range(len(c_rings) - 1):
        for k in range(4):
            nk = (k + 1) % 4
            bm_con.faces.new((c_rings[i][k], c_rings[i][nk], c_rings[i + 1][nk], c_rings[i + 1][k]))
    bm_con.faces.new(tuple(c_rings[0])); bm_con.faces.new(tuple(reversed(c_rings[-1])))
    bmesh.ops.recalc_face_normals(bm_con, faces=bm_con.faces)
    console = create_mesh_object("Interior_CenterConsole_Tunnel", bm_con, col, mat=mats['leather_black'], smooth=True)
    add_bevel(console, width=0.012, segments=3)
    objs.append(console)

    # Carbon-fiber console top deck plate & padded yellow-accent leather armrest lid
    bm_deck = bmesh.new()
    _add_box(bm_deck, (0.0, 0.22, 0.660), (0.295, 0.44, 0.016), (math.radians(-6), 0, 0))
    bmesh.ops.recalc_face_normals(bm_deck, faces=bm_deck.faces)
    deck = create_mesh_object("Interior_Console_CarbonDeck", bm_deck, col, mat=mats['carbon'], smooth=True)
    add_bevel(deck, width=0.003, segments=2)
    objs.append(deck)

    bm_arm = bmesh.new()
    _add_box(bm_arm, (0.0, -0.34, 0.695), (0.310, 0.48, 0.068))
    bmesh.ops.recalc_face_normals(bm_arm, faces=bm_arm.faces)
    armrest = create_mesh_object("Interior_Console_Armrest", bm_arm, col, mat=mats['leather_black'], smooth=True)
    add_bevel(armrest, width=0.022, segments=3)
    objs.append(armrest)

    # TAMBURO AVIATION DRIVE-MODE POD (Y = +0.28, Z = 0.678):
    # Brushed-aluminum base frame, ANIMA left lever, EGO right lever, central jet-throttle selector
    bm_tm = bmesh.new()
    _add_box(bm_tm, (0.0, 0.28, 0.678), (0.225, 0.145, 0.024), (math.radians(-6), 0, 0))
    # Left ANIMA drive selector lever (STRADA / SPORT / CORSA)
    _add_box(bm_tm, (-0.075, 0.29, 0.708), (0.036, 0.078, 0.032), (math.radians(-16), 0, 0))
    # Right EGO custom mode selector lever
    _add_box(bm_tm, ( 0.075, 0.29, 0.708), (0.036, 0.078, 0.032), (math.radians(-16), 0, 0))
    # Central metallic Reverse/Gear jet-throttle pull handle
    _add_box(bm_tm, ( 0.000, 0.22, 0.710), (0.068, 0.032, 0.044), (math.radians(15), 0, 0))
    bmesh.ops.recalc_face_normals(bm_tm, faces=bm_tm.faces)
    tamburo = create_mesh_object("Interior_Tamburo_Controls", bm_tm, col, mat=mats['brushed_alu'], smooth=True)
    add_bevel(tamburo, width=0.003, segments=2)
    objs.append(tamburo)

    # Iconic ANODIZED RED FLIP-UP START/STOP ENGINE COVER (angled slightly open 26 deg!) + Glowing Button!
    bm_flap = bmesh.new()
    _add_box(bm_flap, (0.0, 0.308, 0.718), (0.044, 0.056, 0.008), (math.radians(26), 0, 0))
    bmesh.ops.recalc_face_normals(bm_flap, faces=bm_flap.faces)
    red_flap = create_mesh_object("Interior_Tamburo_RedStartFlap", bm_flap, col, mat=mats['red_anodized'], smooth=True)
    add_bevel(red_flap, width=0.002, segments=2)
    objs.append(red_flap)

    bm_btn = bmesh.new()
    ret = bmesh.ops.create_cone(bm_btn, cap_ends=True, cap_tris=False, segments=20, radius1=0.015, radius2=0.014, depth=0.012)
    bmesh.ops.translate(bm_btn, vec=(0.0, 0.295, 0.692), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_btn, faces=bm_btn.faces)
    start_btn = create_mesh_object("Interior_Tamburo_StartButton", bm_btn, col, mat=mats['led_start_glow'], smooth=True)
    objs.append(start_btn)

    # Twin Hexagonal Cup Holders recessed behind Tamburo
    bm_cup = bmesh.new()
    for cx_c in [-0.055, 0.055]:
        ret_c = bmesh.ops.create_cone(bm_cup, cap_ends=False, cap_tris=False, segments=6,
                                      radius1=0.040, radius2=0.042, depth=0.012)
        bmesh.ops.translate(bm_cup, vec=(cx_c, 0.08, 0.664), verts=ret_c['verts'])
    bmesh.ops.recalc_face_normals(bm_cup, faces=bm_cup.faces)
    cups = create_mesh_object("Interior_Console_CupHolders", bm_cup, col, mat=mats['brushed_alu'], smooth=False)
    objs.append(cups)

    return objs


def build_steering_wheel_and_pedals(col, mats):
    """
    Flat-Bottom 3-Spoke Lamborghini Sports Steering Wheel (LHD at X=-0.39, Y=+0.30, Z=0.935)
    with Yellow 12-o'clock Stripe, Hexagonal Bull-Crest Airbag Pad, Multifunction Switches,
    Large Brushed Aluminum Column-Mounted Paddle Shifters, & Aluminum Sport Pedals!
    """
    objs = []
    root = bpy.data.objects.new("Interior_Steering_Assembly", None)
    col.objects.link(root)
    root.location = (-0.39, 0.30, 0.945)
    # Tilted ergonomically 19 degrees toward the driver!
    root.rotation_euler = (math.radians(-19.0), 0.0, 0.0)

    # 1. Thick Flat-Bottom Sports Steering Rim (Radius ~0.180 m, flattened bottom below Z=-0.145)
    bm_rim = bmesh.new()
    n_u = 56
    n_v = 14
    r_major = 0.178
    r_minor = 0.0185
    rings = []
    for i in range(n_u):
        ang = 2 * math.pi * i / n_u
        cx = r_major * math.cos(ang)
        cz = r_major * math.sin(ang)
        # Flat bottom chord!
        if cz < -0.148:
            cz = -0.148
        p_c = Vector((cx, 0.0, cz))
        # Subtle sports thumb grips at 10-and-2 o'clock
        grip = 1.15 if (math.radians(15) < ang < math.radians(45) or math.radians(135) < ang < math.radians(165)) else 1.0
        rad_dir = Vector((cx, 0.0, cz)).normalized()
        ax_y = Vector((0.0, 1.0, 0.0))
        ring = []
        for k in range(n_v):
            va = 2 * math.pi * k / n_v
            ring.append(bm_rim.verts.new(p_c + rad_dir * (r_minor * grip * math.cos(va)) + ax_y * (r_minor * 1.12 * math.sin(va))))
        rings.append(ring)
    for i in range(n_u):
        ni = (i + 1) % n_u
        for k in range(n_v):
            nk = (k + 1) % n_v
            bm_rim.faces.new((rings[i][k], rings[ni][k], rings[ni][nk], rings[i][nk]))
    bmesh.ops.recalc_face_normals(bm_rim, faces=bm_rim.faces)
    rim = create_mesh_object("Interior_Steering_Rim", bm_rim, col, mat=mats['leather_black'], smooth=True)
    rim.parent = root
    objs.append(rim)

    # Yellow 12-o'clock Centering Ring Band on Top of Steering Rim!
    bm_top = bmesh.new()
    ret = bmesh.ops.create_cone(bm_top, cap_ends=True, cap_tris=False, segments=16,
                                radius1=r_minor + 0.0018, radius2=r_minor + 0.0018, depth=0.016)
    bmesh.ops.rotate(bm_top, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=ret['verts'])
    bmesh.ops.translate(bm_top, vec=(0.0, 0.0, r_major), verts=ret['verts'])
    top_mark = create_mesh_object("Interior_Steering_Yellow12Mark", bm_top, col, mat=mats['leather_yellow'], smooth=True)
    top_mark.parent = root
    objs.append(top_mark)

    # 2. Hexagonal Leather Airbag Pad + Brushed Aluminum 3-Spoke Trim + Thumb Switches
    bm_hub = bmesh.new()
    ret = bmesh.ops.create_cone(bm_hub, cap_ends=True, cap_tris=False, segments=6,
                                radius1=0.068, radius2=0.056, depth=0.055)
    bmesh.ops.rotate(bm_hub, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=ret['verts'])
    bmesh.ops.translate(bm_hub, vec=(0.0, 0.018, 0.0), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_hub, faces=bm_hub.faces)
    hub = create_mesh_object("Interior_Steering_AirbagHub", bm_hub, col, mat=mats['leather_black'], smooth=True)
    add_bevel(hub, width=0.006, segments=2)
    hub.parent = root
    objs.append(hub)

    # Raised Lamborghini Golden Bull Crest Emblem centered on Steering Airbag!
    crest_sw = _create_uv_panel("Interior_Steering_BullCrest", (0.0, -0.013, 0.002), 0.036, 0.042, 0.0,
                                col=col, mat=mats['lambo_crest'])
    add_solidify(crest_sw, thickness=0.003, offset=1.0)
    crest_sw.parent = root
    objs.append(crest_sw)

    # 3 Brushed Aluminum Sculpted Spokes (Left, Right, & Split Bottom Spoke)
    bm_sp = bmesh.new()
    _add_box(bm_sp, (-0.115, 0.008, 0.005), (0.115, 0.022, 0.036))
    _add_box(bm_sp, ( 0.115, 0.008, 0.005), (0.115, 0.022, 0.036))
    _add_box(bm_sp, (-0.022, 0.008, -0.100), (0.018, 0.022, 0.092), (0, math.radians(-10), 0))
    _add_box(bm_sp, ( 0.022, 0.008, -0.100), (0.018, 0.022, 0.092), (0, math.radians( 10), 0))
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    spokes = create_mesh_object("Interior_Steering_Spokes", bm_sp, col, mat=mats['brushed_alu'], smooth=True)
    add_bevel(spokes, width=0.004, segments=2)
    spokes.parent = root
    objs.append(spokes)

    # 3. Large Brushed Aluminum Column-Mounted Paddle Shifters (- Left / + Right) + Steering Column Shroud
    bm_pad = bmesh.new()
    for sgn in [-1.0, 1.0]:
        _add_box(bm_pad, (sgn * 0.115, 0.068, 0.042), (0.044, 0.009, 0.128), (0, math.radians(sgn * -10), math.radians(sgn * 14)))
    bmesh.ops.recalc_face_normals(bm_pad, faces=bm_pad.faces)
    paddles = create_mesh_object("Interior_Steering_PaddleShifters", bm_pad, col, mat=mats['brushed_alu'], smooth=True)
    add_bevel(paddles, width=0.0025, segments=2)
    paddles.parent = root
    objs.append(paddles)

    bm_col = bmesh.new()
    ret = bmesh.ops.create_cone(bm_col, cap_ends=True, cap_tris=False, segments=20, radius1=0.056, radius2=0.064, depth=0.22)
    bmesh.ops.rotate(bm_col, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=ret['verts'])
    bmesh.ops.translate(bm_col, vec=(0.0, 0.15, 0.0), verts=ret['verts'])
    col_shroud = create_mesh_object("Interior_Steering_Column", bm_col, col, mat=mats['satin_black'], smooth=True)
    col_shroud.parent = root
    objs.append(col_shroud)

    # 4. Brushed Stainless Sport Pedals (Accelerator, Brake, Dead-Pedal Footrest) in Driver Footwell!
    bm_ped = bmesh.new()
    _add_box(bm_ped, (-0.58, 0.85, 0.45), (0.080, 0.015, 0.185), (math.radians(-42), 0, 0))  # Dead pedal
    _add_box(bm_ped, (-0.42, 0.82, 0.48), (0.105, 0.016, 0.072), (math.radians(-28), 0, 0))  # Wide brake pedal
    _add_box(bm_ped, (-0.28, 0.86, 0.46), (0.056, 0.015, 0.155), (math.radians(-38), 0, 0))  # Accelerator pedal
    bmesh.ops.recalc_face_normals(bm_ped, faces=bm_ped.faces)
    pedals = create_mesh_object("Interior_Sport_Pedals", bm_ped, col, mat=mats['brushed_alu'], smooth=True)
    add_bevel(pedals, width=0.003, segments=2)
    objs.append(pedals)

    return objs


def _build_sports_seat(name, cx, cy, col, mats, is_rear=False):
    """
    Sculpted Lamborghini Urus Q-Citura Sports Bucket Seat:
      - Quilted hexagonal Q-Citura black leather center cushion & backrest (with yellow stitching!)
      - Deeply sculpted Giallo Taurus yellow contrast side & shoulder bolsters
      - Integrated sports headrest with embossed Lamborghini bull crest!
    """
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = (cx, cy, 0.44 if not is_rear else 0.48)

    w_scale = 0.92 if is_rear else 1.0

    # 1. Center Q-Citura Quilted Cushion & Backrest
    bm_q = bmesh.new()
    _add_box(bm_q, (0.0, 0.14, 0.08), (0.31 * w_scale, 0.44, 0.11), (math.radians(8), 0, 0))
    _add_box(bm_q, (0.0, -0.16, 0.44), (0.30 * w_scale, 0.12, 0.62), (math.radians(-18), 0, 0))
    bmesh.ops.recalc_face_normals(bm_q, faces=bm_q.faces)
    q_mesh = create_mesh_object(f"{name}_QCitura_Center", bm_q, col, mat=mats['leather_qcitura'], smooth=True)
    add_bevel(q_mesh, width=0.025, segments=3)
    add_subsurf(q_mesh, levels=1, render_levels=2)
    q_mesh.parent = root

    # 2. Deeply Sculpted Nero Ade Outer Seat Shell & Back Shell + Integrated Headrest
    bm_blk = bmesh.new()
    # Seat base frame / pedestal
    _add_box(bm_blk, (0.0, 0.08, -0.02), (0.44 * w_scale, 0.46, 0.10))
    # Rear hard seat shell
    _add_box(bm_blk, (0.0, -0.21, 0.43), (0.46 * w_scale, 0.08, 0.64), (math.radians(-18), 0, 0))
    # Integrated tapered Lamborghini sports headrest
    _add_box(bm_blk, (0.0, -0.27, 0.84), (0.24 * w_scale, 0.12, 0.23), (math.radians(-10), 0, 0))
    bmesh.ops.recalc_face_normals(bm_blk, faces=bm_blk.faces)
    s_blk = create_mesh_object(f"{name}_Shell_Black", bm_blk, col, mat=mats['leather_black'], smooth=True)
    add_bevel(s_blk, width=0.024, segments=3)
    add_subsurf(s_blk, levels=1, render_levels=2)
    s_blk.parent = root

    # 3. Sculpted Giallo Taurus Yellow Contrast Side & Shoulder Bolsters!
    bm_yel = bmesh.new()
    for sgn in [-1.0, 1.0]:
        # Thigh side bolster
        _add_box(bm_yel, (sgn * 0.21 * w_scale, 0.14, 0.13), (0.11, 0.46, 0.14), (math.radians(8), math.radians(sgn * -16), 0))
        # Torso & shoulder side bolster
        _add_box(bm_yel, (sgn * 0.21 * w_scale, -0.12, 0.44), (0.11, 0.16, 0.60), (math.radians(-18), math.radians(sgn * -12), math.radians(sgn * 18)))
    # Yellow upper shoulder chevron accent below headrest
    _add_box(bm_yel, (0.0, -0.22, 0.72), (0.34 * w_scale, 0.12, 0.075), (math.radians(-16), 0, 0))
    bmesh.ops.recalc_face_normals(bm_yel, faces=bm_yel.faces)
    s_yel = create_mesh_object(f"{name}_Bolsters_Yellow", bm_yel, col, mat=mats['leather_yellow'], smooth=True)
    add_bevel(s_yel, width=0.026, segments=3)
    add_subsurf(s_yel, levels=1, render_levels=2)
    s_yel.parent = root

    # 4. Headrest Lamborghini Crest Emblem facing forward (+Y)
    cr = _create_uv_panel(f"{name}_Headrest_Crest", (0.0, -0.205, 0.855), 0.044, 0.052, tilt_x_deg=-10.0,
                          col=col, mat=mats['lambo_crest'], facing_neg_y=False)
    cr.parent = root

    return root


def build_cabin_shell_doors_and_seats(col, mats):
    """Front & rear Q-Citura sports seats, inner door panels with speakers/handles/LEDs, carpet, belts & headliner."""
    objs = []

    # 1. Front Driver & Passenger Q-Citura Sports Seats + Rear 3-Passenger Contoured Seats
    objs.append(_build_sports_seat("Interior_Seat_Driver_FL", -0.41, -0.22, col, mats, is_rear=False))
    objs.append(_build_sports_seat("Interior_Seat_Passenger_FR", 0.41, -0.22, col, mats, is_rear=False))
    objs.append(_build_sports_seat("Interior_Seat_Rear_RL", -0.44, -1.18, col, mats, is_rear=True))
    objs.append(_build_sports_seat("Interior_Seat_Rear_RR",  0.44, -1.18, col, mats, is_rear=True))

    # Rear center seat cushion & armrest bridge + Rear Cargo Deck
    bm_rc = bmesh.new()
    _add_box(bm_rc, (0.0, -1.06, 0.56), (0.36, 0.44, 0.14))
    _add_box(bm_rc, (0.0, -1.36, 0.86), (0.36, 0.14, 0.58), (math.radians(-18), 0, 0))
    _add_box(bm_rc, (0.0, -1.88, 0.78), (1.36, 0.92, 0.08))  # Rear cargo shelf behind rear seats!
    bmesh.ops.recalc_face_normals(bm_rc, faces=bm_rc.faces)
    rc_obj = create_mesh_object("Interior_RearCenter_And_Cargo", bm_rc, col, mat=mats['leather_black'], smooth=True)
    add_bevel(rc_obj, width=0.018, segments=2)
    objs.append(rc_obj)

    # 2. Inner Sculpted Door Cards (Front & Rear, Mirrored X) with Hex Handles, Speakers & Ambient LEDs!
    bm_dp = bmesh.new()
    # Main inner door card lining (right side +X, mirrored to -X)
    _add_box(bm_dp, (0.835, 0.28, 0.74), (0.065, 1.06, 0.62))   # Front door panel
    _add_box(bm_dp, (0.835, -0.72, 0.78), (0.065, 0.88, 0.60))  # Rear door panel
    # Padded leather door armrests protruding inward
    _add_box(bm_dp, (0.780, 0.24, 0.73), (0.085, 0.68, 0.068))
    _add_box(bm_dp, (0.780, -0.72, 0.76), (0.085, 0.56, 0.068))
    bmesh.ops.recalc_face_normals(bm_dp, faces=bm_dp.faces)
    dp = create_mesh_object("Interior_DoorPanels", bm_dp, col, mat=mats['leather_black'], smooth=True)
    add_mirror(dp, 'X', use_clip=False)
    add_bevel(dp, width=0.014, segments=2)
    objs.append(dp)

    # Brushed Aluminum Hexagonal Door Pull Handles + Bang & Olufsen Speaker Grilles!
    bm_dh = bmesh.new()
    for hy, hz in [(0.42, 0.89), (-0.54, 0.92)]:
        _add_box(bm_dh, (0.795, hy, hz), (0.025, 0.135, 0.032))
    # Perforated B&O lower door speaker grille rings
    for sy, sz in [(0.56, 0.56), (-0.42, 0.59)]:
        ret = bmesh.ops.create_cone(bm_dh, cap_ends=True, cap_tris=False, segments=20, radius1=0.082, radius2=0.080, depth=0.012)
        bmesh.ops.rotate(bm_dh, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=ret['verts'])
        bmesh.ops.translate(bm_dh, vec=(0.796, sy, sz), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_dh, faces=bm_dh.faces)
    dh = create_mesh_object("Interior_DoorTrim_Handles_Speakers", bm_dh, col, mat=mats['brushed_alu'], smooth=True)
    add_mirror(dh, 'X', use_clip=False)
    add_bevel(dh, width=0.003, segments=2)
    objs.append(dh)

    # Door Ambient LED Light Strips
    bm_da = bmesh.new()
    _add_box(bm_da, (0.792, 0.28, 0.835), (0.010, 0.86, 0.008))
    _add_box(bm_da, (0.792, -0.70, 0.865), (0.010, 0.66, 0.008))
    da = create_mesh_object("Interior_Door_AmbientLED", bm_da, col, mat=mats['led_ambient'], smooth=False)
    add_mirror(da, 'X', use_clip=False)
    objs.append(da)

    # 3. Seat Belts (Woven Nylon Straps from B-Pillar Anchors across Front Seat Sides)
    bm_sb = bmesh.new()
    _add_box(bm_sb, (0.73, -0.22, 0.92), (0.008, 0.048, 0.72), (math.radians(-6), math.radians(-12), 0))
    sb = create_mesh_object("Interior_SeatBelts", bm_sb, col, mat=mats['satin_black'], smooth=False)
    add_mirror(sb, 'X', use_clip=False)
    objs.append(sb)

    # 4. Plush Dark Floor Carpeting + Yellow-Piped Floor Mats + Firewall + Headliner Surround & Rearview Mirror
    bm_fl = bmesh.new()
    _add_box(bm_fl, (0.0, -0.22, 0.35), (1.62, 2.55, 0.04))   # Full cabin floor carpet
    _add_box(bm_fl, (0.0, 1.04, 0.66), (1.60, 0.05, 0.65))    # Front firewall bulkhead
    # Charcoal Alcantara headliner perimeter frame around panoramic roof + Sun visors
    _add_box(bm_fl, (0.0, 0.22, 1.54), (1.28, 0.20, 0.04))    # Front roof header console
    _add_box(bm_fl, (0.0, -1.78, 1.50), (1.22, 0.34, 0.04))   # Rear headliner bridge
    bmesh.ops.recalc_face_normals(bm_fl, faces=bm_fl.faces)
    floor = create_mesh_object("Interior_Carpet_And_Headliner", bm_fl, col, mat=mats['carpet'], smooth=False)
    objs.append(floor)

    # Frameless Auto-Dimming Interior Rearview Mirror mounted at upper windshield center
    bm_rm = bmesh.new()
    _add_box(bm_rm, (0.0, 0.42, 1.44), (0.215, 0.022, 0.056))
    _add_box(bm_rm, (0.0, 0.36, 1.49), (0.026, 0.095, 0.036), (math.radians(28), 0, 0))
    bmesh.ops.recalc_face_normals(bm_rm, faces=bm_rm.faces)
    rm = create_mesh_object("Interior_Rearview_Mirror", bm_rm, col, mat=mats['gloss_black'], smooth=True)
    add_bevel(rm, width=0.005, segments=2)
    objs.append(rm)

    return objs


def build_interior(mats):
    col = get_or_create_collection("04_Luxury_Interior")
    build_dashboard_and_console(col, mats)
    build_steering_wheel_and_pedals(col, mats)
    build_cabin_shell_doors_and_seats(col, mats)
    return col
